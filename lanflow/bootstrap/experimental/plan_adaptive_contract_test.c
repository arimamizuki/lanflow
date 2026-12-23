/* No timed graph and no CPU-specific assumptions. Validate static decisions
   separately from exactly-once execution and the caller-visible ABI. */
static int cores=8;
#define LF_PLAN_TEST_CORES() cores
#include "plan_runtime.c"
#include <assert.h>
static int polls[2],complete[2],inject_fault;
static int32_t source(int32_t *f,int32_t evt,int32_t v){
    (void)v;LfPlanFrameV2 *ctx=(void*)f;
    if(evt==LD_POLL)polls[0]++;
    else if(evt==LD_SENT)f[0]++;
    else if(evt==LD_CLOSED){complete[0]++;return LD_DONE;}
    else return -1;
    if(f[0]>=ctx->scalars[0])return LD_CLOSE;
    f[2]=17000000+f[0];return LD_SEND;
}
static int32_t sink(int32_t *f,int32_t evt,int32_t v){
    LfPlanFrameV2 *ctx=(void*)f;
    if(evt==LD_POLL)polls[1]++;
    else if(evt==LD_RECEIVED){
        if(v!=17000000+f[0])return -1;
        ctx->results[0]+=v;ctx->results[1]=INT32_MIN+f[0]++;
        if(inject_fault && f[0]==2){b_error="adaptive-injected-after-private-update";return LD_DONE;}
    }else return -1;
    if(f[0]>=ctx->scalars[0]){complete[1]++;return LD_DONE;}
    return LD_RECV;
}
int main(void){
    const int32_t healthy[][4]={{0,-1,3000000,3000000},{1,-1,0,0},{2,-1,0,0}};
    const int32_t unknown[][4]={{0,-1,0,-1},{1,-1,0,0},{2,-1,0,0}};
    const int32_t duplicate[][4]={{0,-1,1,1},{0,-1,0,0},{2,-1,0,0}};
    const int32_t cumulative[][4]={{0,-1,0,0},{0,1,0,4000000},{1,-1,0,0},{1,1,0,4000000},{2,-1,0,0}};
    const int32_t (*tabs[2])[4]={healthy,healthy};
    int32_t lengths[2]={3,3},k[]={20,INT32_MAX},cap=17,out[]={111,222};
    LfAdaptiveDesc d={1,2,2,0,lengths,tabs};
    LfStepFn fn[]={source,sink};
    LfPlanProfile p={0,{0,0,0},1,0,1}; /* injection only into the pure selector */
#define SELECT() la_reason(2,&cap,2,k,&d,cores,&p)
#define REAL(desc) lf_plan_run_v2_adaptive(2,fn,&cap,0,NULL,2,k,2,out,(desc))
    assert(SELECT()==LA_PARALLEL);
    p.admitted=0;assert(SELECT()==LA_NO_PROFILE);
    cores=1;assert(SELECT()==LA_CPU);cores=8;
    k[0]=0;assert(SELECT()==LA_SERIAL);k[0]=20;
    tabs[0]=unknown;assert(SELECT()==LA_UNKNOWN);
    tabs[0]=duplicate;assert(SELECT()==LA_UNKNOWN);
    /* Each product fits 2^53 precisely; two rows summed exceed the limit. */
    tabs[0]=cumulative;lengths[0]=5;k[0]=1;assert(SELECT()==LA_UNKNOWN);
    /* Also test scaling by extent across stages. */
    tabs[0]=tabs[1]=healthy;lengths[0]=3;k[0]=INT32_MAX;assert(SELECT()==LA_UNKNOWN);
    k[0]=20;d.version=2;assert(SELECT()==LA_UNKNOWN);d.version=1;
    assert(la_reason(2,&cap,2,k,NULL,cores,&p)==LA_UNKNOWN);
    /* Healthy metadata rejected for promotion is still exactly one serial
       graph, as are missing or future descriptors and unknown work. */
    for(int i=0;i<4;i++){
        d.version=i==2?7:1;tabs[0]=i==3?unknown:healthy;
        polls[0]=polls[1]=complete[0]=complete[1]=0;out[0]=111;out[1]=222;b_error="outer";
        assert(REAL(i==1?NULL:&d)==LD_RAN && polls[0]==1 && polls[1]==1 && complete[0]==1 && complete[1]==1);
        assert(out[0]==340000190 && out[1]==INT32_MIN+19 && !strcmp(b_error,"outer"));
    }
    d.version=1;tabs[0]=healthy;inject_fault=1;cap=1;
    polls[0]=polls[1]=complete[0]=complete[1]=0;
    out[0]=111;out[1]=222;
    assert(REAL(&d)==LD_FATAL_SEND && polls[0]==1 && polls[1]==1);
    assert(out[0]==111 && out[1]==222 && !strcmp(b_error,"outer"));
    /* Invalid semantic arguments are NOT masked by an unknown descriptor. */
    cap=0;polls[0]=polls[1]=0;
    assert(REAL(NULL)==LD_UNSUPPORTED && !polls[0] && !polls[1] && out[0]==111 && out[1]==222);
    puts("adaptive ABI: bounded decisions, refused profiles, one execution, full i32 results, fault atomicity, caller TLS");
    return 0;
}
