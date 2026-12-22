/* Explicit standalone plan modules only. Do not link this host into the
   production thread runtime or infer graph eligibility from this ABI. */
#include "step_domain.h"

enum { LF_PLAN_FRAME_WORDS=4, LF_PLAN_STAGE_ERROR=LD_NO_MEMORY+1 };
typedef struct {
    int32_t word[LF_PLAN_FRAME_WORDS];
} LfPlanFrame;

/* All callbacks must be compiler-certified pure event machines. The source
   can compute its first offer from POLL on a zero frame. All allocations
   and frames are private to this invocation (including concurrent calls).
   Snapshot is optional, four i32s, untouched on non-success. A nonzero
   result is diagnostic and MUST NOT trigger replay on native threads. */
int32_t lf_plan_run(int32_t n,const LfStepFn *fns,const int32_t *caps,int32_t *out) {
    _Static_assert(sizeof(int32_t)==sizeof(int),"domain capacities are 32-bit");
    if(n<2 || !fns || !caps)return LD_UNSUPPORTED;
    for(int32_t i=0;i<n;i++){
        if(!fns[i] || (i<n-1 && caps[i]<=0))return LD_UNSUPPORTED;
    }
    LfStepDesc *desc=calloc((size_t)n,sizeof(*desc));
    LfPlanFrame *frames=calloc((size_t)n,sizeof(*frames));
    if(!desc || !frames){free(desc);free(frames);return LD_NO_MEMORY;}
    for(int32_t i=0;i<n;i++){
        desc[i].step=fns[i];desc[i].frame=frames[i].word;
        /* Explicit catch/send-failure handlers are outside the proof. */
        desc[i].caught_send=0;
    }
    LfStepResult r=ld_run(desc,n,caps,16);
    int status=r.status;
    if(r.error){
        fprintf(stderr,"LanFlow experimental pipeline: %s\n",r.error);
        if(status==LD_RAN)status=LF_PLAN_STAGE_ERROR;
    }
    if(status==LD_RAN && out)memcpy(out,frames[n-1].word,sizeof(frames[n-1].word));
    free(frames);free(desc);return status;
}
