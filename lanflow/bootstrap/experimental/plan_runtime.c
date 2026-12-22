#if defined(__linux__) && !defined(_GNU_SOURCE)
#define _GNU_SOURCE 1
#endif
/* Link only when an explicit plan artifact requests this host. No callback
   may enter arbitrary native code or depend on a different TU's TLS. */
#include "step_domain.h"

enum { LF_PLAN_FRAME_WORDS=4, LF_PLAN_STAGE_ERROR=LD_NO_MEMORY+1 };
typedef struct { int32_t word[LF_PLAN_FRAME_WORDS]; } LfPlanFrame;
/* LLVM type { [4 x i32], ptr, i32 }. Never cast a Bytes backing store
   to int32_t*: lengths and addresses here are in bytes. */
typedef struct {
    LfPlanFrame prefix;
    const uint8_t *bytes;
    int32_t length;
} LfBytesPlanFrame;
_Static_assert(offsetof(LfBytesPlanFrame,bytes)==16 &&
               offsetof(LfBytesPlanFrame,length)==16+sizeof(void*),"plan frame ABI");
_Static_assert(sizeof(int32_t)==sizeof(int),"domain capacities are 32-bit");

static int32_t lf_plan_core(int32_t n,const LfStepFn *fns,const int32_t *caps,
                            int captures,const uint8_t *data,int32_t len,int32_t *out) {
    if(n<2 || !fns || !caps || len<0 || (len>0 && !data))return LD_UNSUPPORTED;
    if(data && len && out){
        /* Reject a diagnostic output slot that would mutate borrowed input.
           Use differences rather than wrapping end-address arithmetic. */
        uintptr_t a=(uintptr_t)data,b=(uintptr_t)out;
        if(a<=b ? b-a<(uintptr_t)len : a-b<sizeof(LfPlanFrame))return LD_UNSUPPORTED;
    }
    for(int32_t i=0;i<n;i++){
        if(!fns[i] || (i<n-1 && caps[i]<=0))return LD_UNSUPPORTED;
    }
    LfStepDesc *desc=calloc((size_t)n,sizeof(*desc));
    /* Keep the smaller R6 frame unchanged when captures aren't requested. */
    void *frames=calloc((size_t)n,captures?sizeof(LfBytesPlanFrame):sizeof(LfPlanFrame));
    if(!desc || !frames){free(desc);free(frames);return LD_NO_MEMORY;}
    for(int32_t i=0;i<n;i++){
        desc[i].step=fns[i];
        if(captures){
            LfBytesPlanFrame *f=&((LfBytesPlanFrame*)frames)[i];
            f->bytes=data;f->length=len;desc[i].frame=f->prefix.word;
        }else desc[i].frame=((LfPlanFrame*)frames)[i].word;
        /* Explicit catch/send-failure handlers are outside the proof. */
        desc[i].caught_send=0;
    }
    LfStepResult r=ld_run(desc,n,caps,16);
    int status=r.status;
    if(r.error){
        fprintf(stderr,"LanFlow experimental pipeline: %s\n",r.error);
        if(status==LD_RAN)status=LF_PLAN_STAGE_ERROR;
    }
    if(status==LD_RAN && out)memcpy(out,desc[n-1].frame,sizeof(LfPlanFrame));
    free(frames);free(desc);return status;
}

/* Optional snapshots contain four i32s. A failed call never publishes or
   replays. Inputs, including descriptor arrays, are trusted compiler objects. */
int32_t lf_plan_run(int32_t n,const LfStepFn *fns,const int32_t *caps,int32_t *out) {
    return lf_plan_core(n,fns,caps,0,NULL,0,out);
}

/* data must describe len initialized, immutable bytes from a live backing
   store; NULL is permitted only at length zero. Neither pointer nor frame
   is retained after this synchronous call. No rolling cursor/global state
   is shared between separate invocations. Length originates from the owner,
   not an unchecked source-program count. */
int32_t lf_plan_run_bytes(int32_t n,const LfStepFn *fns,const int32_t *caps,
                          const uint8_t *data,int32_t len,int32_t *out) {
    return lf_plan_core(n,fns,caps,1,data,len,out);
}

/* v2: pass independent immutable spans and scalar values, with a private
   result vector owned by the sink. LLVM layouts: {ptr,i32} and
   {[4 x i32],ptr,ptr,ptr}. R6/R7 frame layouts/entry symbols are unchanged.
   All descriptor pointers, lengths and array extents come from a certified
   emitter. Limits below are a pre-execution ABI check, not a graph proof. */
enum { LF_PLAN_MAX_ARITY=64 };
typedef struct { const uint8_t *bytes; int32_t length; } LfPlanSpanV2;
typedef struct {
    LfPlanFrame prefix;
    const LfPlanSpanV2 *spans;
    const int32_t *scalars;
    int32_t *results; /* private to the final stage; NULL elsewhere */
} LfPlanFrameV2;
_Static_assert(offsetof(LfPlanSpanV2,length)==sizeof(void*) &&
               offsetof(LfPlanFrameV2,spans)==16 &&
               offsetof(LfPlanFrameV2,scalars)==16+sizeof(void*) &&
               offsetof(LfPlanFrameV2,results)==16+2*sizeof(void*),"v2 plan ABI");
static int lf_plan_overlaps(const void *a,size_t na,const void *b,size_t nb) {
    if(!na || !nb)return 0;
    uintptr_t x=(uintptr_t)a,y=(uintptr_t)b;
    return x<=y ? y-x<na : x-y<nb;
}
/* One blocking OS worker per certified stage. Channel transitions share
   a domain-local monitor; no stage computation holds it. Targeted wakes
   revoke the park registration BEFORE signalling, so a wake in flight
   cannot be mistaken for a deadlocked graph. */
typedef struct LfParDomain LfParDomain;
typedef struct {LfParDomain *d;int index,park;BNotify cv;BThread thread;const char *error;} LfParStage;
struct LfParDomain {
    BMutex mu;BNotify start;int gate,n,live,parked;
    const LfStepDesc *desc;LfParStage *s;LfStepEdge *q;LfStepResult r;
};
static int lf_parallel_cpu(void){
#ifdef LF_PLAN_TEST_CPU
    return LF_PLAN_TEST_CPU();
#elif defined(_WIN32)
    DWORD_PTR p=0,sys=0;
    return GetProcessAffinityMask(GetCurrentProcess(),&p,&sys) && (p&(p-1));
#elif defined(__linux__)
    cpu_set_t set;
    return !sched_getaffinity(0,sizeof(set),&set) && CPU_COUNT(&set)>1;
#else
    return sysconf(_SC_NPROCESSORS_ONLN)>1;
#endif
}
static void lp_wake(LfParDomain *d,int i,int action){
    if(d->s[i].park==action+1){
        d->s[i].park=0;d->parked--;b_notify_one(&d->s[i].cv);
    }
}
static void lp_stop(LfParDomain *d,int code,const char *error){
    if(d->r.status!=LD_RAN)return;
    d->r=(LfStepResult){code,error};
    for(int i=0;i<d->n;i++)if(d->s[i].park)b_notify_one(&d->s[i].cv);
}
static void lp_quiescence(LfParDomain *d){
    if(d->live && d->parked==d->live)lp_stop(d,LD_STALLED,NULL);
}
static void lp_wait(LfParStage *s,int action){
    LfParDomain *d=s->d;
    s->park=action+1;d->parked++;
    lp_quiescence(d);
    while(s->park && d->r.status==LD_RAN)b_notify_wait(&s->cv,&d->mu);
    if(s->park){s->park=0;d->parked--;}
}
static void lp_close(LfParDomain *d,int j,const char *cause){
    d->q[j].closed=1;if(!d->q[j].cause)d->q[j].cause=cause;
    lp_wake(d,j,LD_SEND);lp_wake(d,j+1,LD_RECV);
}
#ifdef _WIN32
static DWORD WINAPI lp_worker(void *arg){
#else
static void *lp_worker(void *arg){
#endif
    LfParStage *s=arg;LfParDomain *d=s->d;int i=s->index;
    b_native_lock(&d->mu);
    while(!d->gate)b_notify_wait(&d->start,&d->mu);
    if(d->gate<0){b_native_unlock(&d->mu);return 0;}
    const LfStepDesc *x=&d->desc[i];int ev=LD_POLL;int32_t v=0;
    for(;;){
        if(d->r.status!=LD_RAN)break;
        b_native_unlock(&d->mu);
        /* Each invocation starts on a fresh worker, with its own TLS.
           The compiler must exclude helpers that fail via foreign TU TLS. */
        int a=x->step(x->frame,ev,v);
        const char *error=b_error;
        b_native_lock(&d->mu);
        if(d->r.status!=LD_RAN)break;
        if(error || a==LD_DONE){
            s->error=error;
            if(error && i)lp_close(d,i-1,error);
            if(i+1<d->n)lp_close(d,i,NULL);
            d->live--;lp_quiescence(d);break;
        }
        if(a==LD_SEND && i+1<d->n){
            LfStepEdge *q=&d->q[i];
            while(q->count==q->cap && !q->closed && d->r.status==LD_RAN)lp_wait(s,a);
            if(d->r.status!=LD_RAN)break;
            if(q->closed){lp_stop(d,LD_FATAL_SEND,q->cause?q->cause:"send on closed channel");break;}
            q->v[q->wr]=x->frame[2];q->wr=q->wr+1==q->cap?0:q->wr+1;
            q->count++;lp_wake(d,i+1,LD_RECV);ev=LD_SENT;v=0;
        }else if(a==LD_RECV && i){
            LfStepEdge *q=&d->q[i-1];
            while(!q->count && !q->closed && d->r.status==LD_RAN)lp_wait(s,a);
            if(d->r.status!=LD_RAN)break;
            v=0;if(q->count){v=q->v[q->rd];q->rd=q->rd+1==q->cap?0:q->rd+1;
                q->count--;lp_wake(d,i-1,LD_SEND);}
            ev=LD_RECEIVED;
        }else if(a==LD_CLOSE && i+1<d->n){
            lp_close(d,i,NULL);ev=LD_CLOSED;v=0;
        }else{lp_stop(d,LD_BAD_STEP,NULL);break;}
    }
    b_native_unlock(&d->mu);return 0;
}
static int lp_start(LfParStage *s){
#ifdef LF_PLAN_TEST_START
    if(!LF_PLAN_TEST_START(s->index))return 0;
#endif
#ifdef _WIN32
    s->thread=CreateThread(NULL,0,lp_worker,s,0,NULL);return s->thread!=NULL;
#else
    return pthread_create(&s->thread,NULL,lp_worker,s)==0;
#endif
}
static void lp_join(LfParStage *s){
#ifdef _WIN32
    if(WaitForSingleObject(s->thread,INFINITE)!=WAIT_OBJECT_0)abort();
    CloseHandle(s->thread);
#else
    if(pthread_join(s->thread,NULL))abort();
#endif
}
/* Caller validated n, bounds, private frames, callback/frame uniqueness,
   and uncaught sends. A resource failure can select serial only if zero
   callbacks ran; the entry barrier is not released until all workers exist. */
static LfStepResult lp_run(const LfStepDesc *desc,int n,const int *caps){
    if(!lf_parallel_cpu())return ld_run(desc,n,caps,16);
    LfParStage s[LF_PLAN_MAX_ARITY]={0};LfStepEdge q[LF_PLAN_MAX_ARITY]={0};
    LfParDomain d={0};d.desc=desc;d.n=d.live=n;d.s=s;d.q=q;d.r.status=LD_RAN;
    if(b_mutex_init(&d.mu))return ld_run(desc,n,caps,16);
    if(b_notify_init(&d.start)){b_mutex_free(&d.mu);return ld_run(desc,n,caps,16);}
    int cvs=0,created=0,started=0;
    for(;cvs<n;cvs++)if(b_notify_init(&s[cvs].cv))goto cleanup;
    for(int i=0;i<n-1;i++){
        q[i].cap=caps[i];q[i].v=calloc((size_t)caps[i],sizeof(int32_t));
        if(!q[i].v)goto cleanup;
    }
    for(;created<n;created++){
        s[created].d=&d;s[created].index=created;
        if(!lp_start(&s[created]))break;
    }
    started=(created==n);
    b_native_lock(&d.mu);d.gate=started?1:-1;b_notify_all(&d.start);b_native_unlock(&d.mu);
    for(int i=0;i<created;i++)lp_join(&s[i]);
    if(started && d.r.status==LD_RAN)
        for(int i=0;i<n;i++)if(s[i].error){d.r.error=s[i].error;break;}
cleanup:
    for(int i=0;i<n-1;i++)free(q[i].v);
    while(cvs)b_notify_free(&s[--cvs].cv);
    b_notify_free(&d.start);b_mutex_free(&d.mu);
    if(!started)return ld_run(desc,n,caps,16);
    return d.r;
}
static int32_t lf_plan_v2_mode(int parallel,int32_t n,const LfStepFn *fns,const int32_t *caps,
                       int32_t ns,const LfPlanSpanV2 *spans,
                       int32_t nk,const int32_t *scalars,
                       int32_t nr,int32_t *out){
    if(n<2 || n>LF_PLAN_MAX_ARITY || !fns || !caps ||
       ns<0 || ns>LF_PLAN_MAX_ARITY || (ns && !spans) ||
       nk<0 || nk>LF_PLAN_MAX_ARITY || (nk && !scalars) ||
       nr<1 || nr>LF_PLAN_MAX_ARITY || !out)return LD_UNSUPPORTED;
    size_t nb=(size_t)nr*sizeof(*out);
    if(lf_plan_overlaps(out,nb,fns,(size_t)n*sizeof(*fns)) ||
       lf_plan_overlaps(out,nb,caps,(size_t)(n-1)*sizeof(*caps)) ||
       lf_plan_overlaps(out,nb,spans,(size_t)ns*sizeof(*spans)) ||
       lf_plan_overlaps(out,nb,scalars,(size_t)nk*sizeof(*scalars)))return LD_UNSUPPORTED;
    for(int i=0;i<ns;i++){
        int32_t len=spans[i].length;
        if(len<0 || (len && !spans[i].bytes) ||
           lf_plan_overlaps(out,nb,spans[i].bytes,(size_t)len))return LD_UNSUPPORTED;
    }
    for(int i=0;i<n;i++)if(!fns[i] || (i<n-1 && caps[i]<=0))return LD_UNSUPPORTED;
    /* Stack sizes are bounded by the ABI's static arity, not payload sizes,
       queue capacities or source-program loop counts. The span storage is
       synchronously borrowed, never duplicated or retained after return. */
    LfPlanFrameV2 frames[LF_PLAN_MAX_ARITY];
    LfStepDesc desc[LF_PLAN_MAX_ARITY];
    int32_t local[LF_PLAN_MAX_ARITY]={0};
    for(int i=0;i<n;i++){
        frames[i]=(LfPlanFrameV2){ {{0}}, spans,scalars,i==n-1?local:NULL };
        desc[i]=(LfStepDesc){fns[i],frames[i].prefix.word,0,0};
    }
    LfStepResult r=parallel?lp_run(desc,n,caps):ld_run(desc,n,caps,16);
    if(r.error){
        fprintf(stderr,"LanFlow experimental pipeline: %s\n",r.error);
        return r.status==LD_RAN?LF_PLAN_STAGE_ERROR:r.status;
    }
    /* out is a plain private caller temporary, NEVER an array of atomics.
       Final source-level publication order is the compiler's responsibility. */
    if(r.status==LD_RAN)memcpy(out,local,nb);
    return r.status;
}
int32_t lf_plan_run_v2(int32_t n,const LfStepFn *f,const int32_t *c,
    int32_t ns,const LfPlanSpanV2 *sp,int32_t nk,const int32_t *k,int32_t nr,int32_t *o){
    return lf_plan_v2_mode(0,n,f,c,ns,sp,nk,k,nr,o);
}
int32_t lf_plan_run_v2_parallel(int32_t n,const LfStepFn *f,const int32_t *c,
    int32_t ns,const LfPlanSpanV2 *sp,int32_t nk,const int32_t *k,int32_t nr,int32_t *o){
    return lf_plan_v2_mode(1,n,f,c,ns,sp,nk,k,nr,o);
}
