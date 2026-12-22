/* Deterministic control-plane and parallelism tests; helpers here model
   the host contract, NOT a substitute for emitted programs. */
#if defined(__linux__)
#define _GNU_SOURCE 1
#endif
#include <stdatomic.h>
static int cpu_ok=1,fail_i=-1;
#ifndef LF_PLAN_TEST_REAL_AFFINITY
#define LF_PLAN_TEST_CPU() cpu_ok
#endif
#define LF_PLAN_TEST_START(i) ((i)!=fail_i)
#include "plan_runtime.c"
static _Atomic int arrivals,polled,other_threads,joined_errors;
static _Thread_local int on_caller;
enum { PLAIN,OVERLAP,FAULT,STALL,DRAIN,TWO_ERRORS };
static void pause_ms(void){
#ifdef _WIN32
    Sleep(1);
#else
    struct timespec t={0,1000000L};nanosleep(&t,NULL);
#endif
}
static int poll_mark(int mode){
    atomic_fetch_add(&polled,1);
    if(!on_caller)atomic_fetch_add(&other_threads,1);
    if(mode==OVERLAP || mode==TWO_ERRORS){
        atomic_fetch_add(&arrivals,1);
        int i;for(i=0;i<2000 && atomic_load(&arrivals)<2;i++)pause_ms();
        if(i==2000){b_error="callbacks cannot overlap";return 0;}
    }
    return 1;
}
static int32_t src(int32_t *f,int32_t e,int32_t ignored){
    (void)ignored;LfPlanFrameV2 *c=(void*)f;int m=c->scalars[1];
    if(e==LD_POLL){
        if(!poll_mark(m))return -1;
        if(m==TWO_ERRORS){b_error="source first in join";atomic_fetch_add(&joined_errors,1);return -1;}
    }else if(e==LD_SENT)f[0]++;else if(e==LD_CLOSED)return LD_DONE;else return -1;
    if(f[0]==c->scalars[0])return LD_CLOSE;
    f[2]=f[0]+13;return LD_SEND;
}
static int32_t sink(int32_t *f,int32_t e,int32_t v){
    LfPlanFrameV2 *c=(void*)f;int n=c->scalars[0],m=c->scalars[1];
    if(e==LD_POLL){
        if(!poll_mark(m))return -1;
        if(m==TWO_ERRORS){b_error="sink last in join";atomic_fetch_add(&joined_errors,1);return -1;}
        if(m==STALL)return LD_DONE;
    }else if(e==LD_RECEIVED){
        if(v!=(f[0]<n?f[0]+13:0)){b_error="bad FIFO/drain";return -1;}
        c->results[0]+=v;c->results[1]++;f[0]++;
        if(m==FAULT && f[0]==3){b_error="sink after private update";return -1;}
    }else return -1;
    return f[0]==n+(m==DRAIN)?LD_DONE:LD_RECV;
}
static int check(int m,int cap,int expect,int worker_polls){
    int32_t k[]={127,m},o[]={-99,-98};LfStepFn fs[]={src,sink};
    arrivals=polled=other_threads=joined_errors=0;
    int st=lf_plan_run_v2_parallel(2,fs,&cap,0,NULL,2,k,2,o);
    if(st!=expect || other_threads!=worker_polls || polled!=2 || strcmp(b_error,"outer"))return 0;
    if(m==TWO_ERRORS && joined_errors!=2)return 0;
    if(st!=LD_RAN)return o[0]==-99 && o[1]==-98;
    return o[0]==(126+26)*127/2 && o[1]==127+(m==DRAIN);
}
static int exact_join_error(void){
    int32_t k[]={1,TWO_ERRORS},o[2]={0},cap=1;
    LfPlanFrameV2 x={{{0}},NULL,k,NULL},y={{{0}},NULL,k,o};
    LfStepDesc d[]={{src,x.prefix.word,0,0},{sink,y.prefix.word,0,0}};
    arrivals=0;joined_errors=0;
    LfStepResult r=lp_run(d,2,&cap);
    return r.status==LD_RAN && joined_errors==2 && r.error && !strcmp(r.error,"source first in join");
}
int main(void){
    on_caller=1;b_error="outer";
#ifdef LF_PLAN_TEST_REAL_AFFINITY
    if(lf_parallel_cpu())return 10; /* launch constrained to one processor */
    if(!check(PLAIN,1,LD_RAN,0))return 11;
    puts("one-CPU affinity: callbacks ran once on caller only");return 0;
#endif
    if(!exact_join_error())return 12;
    if(!check(OVERLAP,3,LD_RAN,2))return 1;
    if(!check(DRAIN,2,LD_RAN,2))return 2;
    for(int i=0;i<10;i++)if(!check(FAULT,1,LD_FATAL_SEND,2) || !check(STALL,1,LD_STALLED,2))return 3;
    if(!check(TWO_ERRORS,1,LF_PLAN_STAGE_ERROR,2))return 4;
    for(int i=0;i<2;i++){fail_i=i;if(!check(PLAIN,1,LD_RAN,0))return 5;}
    fail_i=-1;cpu_ok=0;if(!check(PLAIN,3,LD_RAN,0))return 6;
    puts("parallel actions: real compute overlap, FIFO/drain, stall/fault, TLS, join and before-start fallback");
    return 0;
}
