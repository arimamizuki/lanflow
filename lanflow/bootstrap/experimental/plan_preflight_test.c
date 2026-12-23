/* Host-level refusal and fail-stop tests; not a generated graph. */
#include "plan_runtime.c"
static int calls;
static int32_t done(int32_t *f,int32_t ev,int32_t v){
    (void)f;(void)ev;(void)v;calls++;return LD_DONE;
}
static int32_t fails(int32_t *f,int32_t ev,int32_t v){
    (void)f;(void)ev;(void)v;b_error="test-only fault";return -1;
}
static int32_t offers(int32_t *f,int32_t ev,int32_t v){
    (void)v;if(ev==LD_SENT)f[0]++;f[2]=3;return LD_SEND;
}
int main(void){
    int32_t cap[]={1},s[]={11,12,13,14},original[4];
    memcpy(original,s,sizeof(s));LfStepFn f[]={done,NULL};
    if(lf_plan_run(2,f,cap,s)!=LD_UNSUPPORTED || calls)return 1;
    f[1]=done;cap[0]=0;
    if(lf_plan_run(2,f,cap,s)!=LD_UNSUPPORTED || calls)return 2;
    cap[0]=1;f[0]=offers;
    if(lf_plan_run(2,f,cap,s)!=LD_STALLED || calls!=1)return 3;
    f[1]=fails;b_error="outside";
    if(lf_plan_run(2,f,cap,s)!=LD_FATAL_SEND || strcmp(b_error,"outside"))return 4;
    f[0]=done;
    if(lf_plan_run(2,f,cap,s)!=LF_PLAN_STAGE_ERROR || strcmp(b_error,"outside"))return 5;
    if(memcmp(s,original,sizeof(s)))return 6;
    f[1]=done;
    if(lf_plan_run(2,f,cap,NULL)!=LD_RAN)return 7;
    puts("plan preflight/failure: no replay, unchanged snapshot and restored TLS");return 0;
}
