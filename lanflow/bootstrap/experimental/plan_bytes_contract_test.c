/* Raw host ABI conformance, NOT a substitute for compiled LanFlow stages.
   The generated-stage probe is separate. */
#include "plan_runtime.c"
static int called;
static const LfBytesPlanFrame *context(int32_t *f){
    return (const LfBytesPlanFrame*)(const void*)f;
}
static int32_t source(int32_t *f,int32_t event,int32_t ignored){
    (void)ignored;called++;
    const LfBytesPlanFrame *c=context(f);
    if(event==LD_SENT)f[0]++;
    else if(event==LD_CLOSED)return LD_DONE;
    else if(event!=LD_POLL)return -1;
    if(f[0]==c->length)return LD_CLOSE;
    f[2]=c->bytes[f[0]];return LD_SEND;
}
static int32_t sink(int32_t *f,int32_t event,int32_t value){
    called++;const LfBytesPlanFrame *c=context(f);
    if(event==LD_RECEIVED){
        if(f[0]>=c->length || value!=c->bytes[f[0]]){b_error="wrong input order";return -1;}
        f[3]+=value;f[0]++;
    }else if(event!=LD_POLL)return -1;
    return f[0]==c->length?LD_DONE:LD_RECV;
}
static int32_t fail(int32_t *f,int32_t e,int32_t v){
    (void)e;(void)v;f[3]=987;b_error="injected before join";return -1;
}
int main(void){
    uint8_t arena[258];for(size_t i=0;i<sizeof(arena);i++)arena[i]=(uint8_t)(i*131+255);
    LfStepFn fs[]={source,sink};int32_t caps[]={1},out[]={-1,-2,-3,-4},overlap[8]={0};
    if(lf_plan_run_bytes(2,fs,caps,NULL,1,out)!=LD_UNSUPPORTED ||
       lf_plan_run_bytes(2,fs,caps,arena,-1,out)!=LD_UNSUPPORTED ||
       lf_plan_run_bytes(2,fs,caps,(uint8_t*)out+1,3,out)!=LD_UNSUPPORTED ||
       lf_plan_run_bytes(2,fs,caps,(uint8_t*)overlap,9,overlap+2)!=LD_UNSUPPORTED || called)return 1;
    if(lf_plan_run_bytes(2,fs,caps,NULL,0,out)!=LD_RAN || out[0] || out[3])return 2;
    for(int n=1,sum=0;n<=257;n++){
        sum+=arena[n];
        if(lf_plan_run_bytes(2,fs,caps,arena+1,n,out)!=LD_RAN || out[0]!=n || out[3]!=sum)return 3;
    }
    int32_t before[4];memcpy(before,out,sizeof(before));
    fs[1]=fail;b_error="outer";
    if(lf_plan_run_bytes(2,fs,caps,arena,257,out)!=LD_FATAL_SEND ||
       memcmp(before,out,sizeof(before)) || strcmp(b_error,"outer"))return 4;
    b_error=NULL;puts("bytes ABI: immutable spans, empty/non-empty, preflight, close, fail-stop");return 0;
}
