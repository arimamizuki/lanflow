/* Link this bridge to the separate experimental emitter's relay module,
   generated from experimental_step_relay.lf, not to a handwritten relay. */
#include "step_domain.h"
extern int32_t lf_step_relay(int32_t*,int32_t,int32_t);
static int32_t word(int i){
    static const int32_t edge[]={INT32_MIN,INT32_MAX,-1,0,1};
    return i<5?edge[i]:i*37-123;
}
static int32_t transform(int32_t x){
    uint32_t bits=(uint32_t)x*3u+1u;int32_t out;
    memcpy(&out,&bits,sizeof(out));return out;
}
static int32_t src(int32_t *f,int32_t e,int32_t unused){
    (void)unused;
    if(e==LD_SENT)f[0]++;
    else if(e!=LD_POLL)return -1;
    if(f[0]==17)return LD_DONE;
    f[2]=word(f[0]);return LD_SEND;
}
static int32_t dst(int32_t *f,int32_t e,int32_t v){
    if(e==LD_RECEIVED){
        if(v!=(f[0]<17?transform(word(f[0])):0)){b_error="wrong output";return -1;}
        f[0]++;
    }else if(e!=LD_POLL)return -1;
    return f[0]==18?LD_DONE:LD_RECV;
}
int main(void){
    for(int cap=1;cap<=7;cap++)for(int budget=1;budget<=16;budget++){
        int32_t a[3]={0},b[3]={0},c[3]={0};
        int caps[]={cap,(cap%4)+1};
        LfStepDesc d[]={{src,a,0,1},{lf_step_relay,b,0,1},{dst,c,0,1}};
        LfStepResult r=ld_run(d,3,caps,budget);
        if(r.status!=LD_RAN || r.error || a[0]!=17 || b[0]!=17 ||
           b[1]!=2 || c[0]!=18)return 1;
    }
    puts("generated relay: 112 schedule/capacity combinations, exact outputs");return 0;
}
