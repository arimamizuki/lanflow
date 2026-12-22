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
