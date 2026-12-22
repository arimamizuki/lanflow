/* Host contract only: callbacks here are testing the ABI, not evidence
   that an arbitrary source language graph may be selected. */
#include "plan_runtime.c"
static const LfPlanFrameV2 *ctx(int32_t *f){return (const void*)f;}
static int calls;
static int32_t produce(int32_t *f,int32_t e,int32_t unused){
    (void)unused;calls++;
    const LfPlanFrameV2 *c=ctx(f);
    if(c->results)return -1;
    if(e==LD_SENT)f[0]++;else if(e==LD_CLOSED)return LD_DONE;else if(e!=LD_POLL)return -1;
    if(f[0]>=c->scalars[0])return LD_CLOSE;
    /* Two different-sized spans are legal. Do not index by the loop
       bound until checking the length of the corresponding span. */
    int v=c->scalars[1];
    for(int j=0;j<2;j++)v+=f[0]<c->spans[j].length?c->spans[j].bytes[f[0]]:-1;
    f[2]=v;return LD_SEND;
}
static int32_t consume(int32_t *f,int32_t e,int32_t v){
    calls++;const LfPlanFrameV2 *c=ctx(f);
    if(e==LD_RECEIVED){
        c->results[0]+=v;c->results[1]+=(v&1);f[0]++;
        if(c->scalars[2]==f[0]){b_error="injected after private sink update";return -1;}
    }else if(e!=LD_POLL)return -1;
    return f[0]>=c->scalars[0]?LD_DONE:LD_RECV;
}
int main(void){
    const uint8_t a[]={255,9,0},b[]={0,250};
    LfPlanSpanV2 sp[]={{a,3},{b,2}};LfStepFn f[]={produce,consume};
    int32_t cap=1,k[]={12,4,-1},o[]={91,92},bad[4]={0};
    #define CALL() lf_plan_run_v2(2,f,&cap,2,sp,3,k,2,o)
    cap=0;if(CALL()!=LD_UNSUPPORTED || o[0]!=91 || calls)return 1;cap=1;
    sp[0].bytes=NULL;if(CALL()!=LD_UNSUPPORTED || calls)return 2;sp[0].bytes=a;
    sp[1].length=-1;if(CALL()!=LD_UNSUPPORTED || calls)return 3;sp[1].length=2;
    if(lf_plan_run_v2(2,f,&cap,2,sp,3,k,2,k+1)!=LD_UNSUPPORTED || calls)return 4;
    LfPlanSpanV2 overlap[]={{(const uint8_t*)bad+2,8},{NULL,0}};
    if(lf_plan_run_v2(2,f,&cap,2,overlap,3,k,2,bad)!=LD_UNSUPPORTED || calls)return 5;
    if(lf_plan_run_v2(2,f,&cap,65,sp,3,k,2,o)!=LD_UNSUPPORTED ||
       lf_plan_run_v2(2,f,&cap,2,sp,3,k,65,o)!=LD_UNSUPPORTED || calls)return 6;
    int32_t sum=0,odd=0;
    for(int i=0;i<k[0];i++){
        int v=k[1]+(i<3?a[i]:-1)+(i<2?b[i]:-1);sum+=v;odd+=v&1;
    }
    if(CALL()!=LD_RAN || o[0]!=sum || o[1]!=odd)return 7;
    /* Capacity one, producer still active when sink aborts. Its two
       partial accumulators must not reach either caller result. */
    k[2]=2;b_error="outer";
    if(CALL()!=LD_FATAL_SEND || o[0]!=sum || o[1]!=odd || strcmp(b_error,"outer"))return 8;
    k[0]=-5;k[2]=-1;
    if(CALL()!=LD_RAN || o[0] || o[1] || strcmp(b_error,"outer"))return 9;
    b_error=NULL;puts("v2 contract: spans/scalars, close, post-join results, fail-stop, TLS");return 0;
}
