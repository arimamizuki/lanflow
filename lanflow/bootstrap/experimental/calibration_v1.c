/* Synthetic independent calibration, not a timing harness for any product
   workload. Emit serial/parallel paired timings with identical checksum. */
#include "plan_runtime.c"
static double ns(void){
#ifdef _WIN32
    LARGE_INTEGER v,h;QueryPerformanceCounter(&v);QueryPerformanceFrequency(&h);
    return 1e9*(double)v.QuadPart/(double)h.QuadPart;
#else
    struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return 1e9*t.tv_sec+t.tv_nsec;
#endif
}
static uint32_t body(uint32_t z,int k,int family,const uint8_t *bytes){
    if(family==0){for(int i=0;i<k;i++){z=z*3u+17u;z^=z>>5;}}
    if(family==1){for(int i=0;i<k;i++){z=(z>>5)+bytes[z&255u]+z*3u;}}
    if(family==2){for(int i=0;i<k;i++){z=(z<<7 | z>>25)*19u+3u;}}
    if(family==3){for(int i=0;i<k;i++){z+=(uint32_t)i*7u+13u;}}
    return z;
}
static int32_t act(int s,int32_t *f,int32_t e,int32_t v){
    LfPlanFrameV2 *c=(void*)f;const int32_t *k=c->scalars;
    int n=k[0],last=k[1]-1,family=k[2],eff=k[3+s];
    if(e==LD_SENT || (s==last && e==LD_RECEIVED))f[0]++;
    if(e==LD_RECEIVED || (s==0 && f[0]<n)){
        uint32_t x=body(s==0?(uint32_t)f[0]:(uint32_t)v,eff,family,c->spans[0].bytes);
        if(s==last)c->results[0]^=(int32_t)x;
        else{f[2]=(int32_t)x;return LD_SEND;}
    }
    if(f[0]>=n)return LD_DONE;
    return LD_RECV;
}
#define CB(i) static int32_t f##i(int32_t *f,int32_t e,int32_t v){return act(i,f,e,v);}
CB(0) CB(1) CB(2) CB(3) CB(4)
int main(int argc,char **argv){
    if(argc!=10)return 2;
    int family=atoi(argv[1]),n=atoi(argv[2]),cap=atoi(argv[3]),m=atoi(argv[4]);
    LfStepFn f[]={f0,f1,f2,f3,f4};int caps[]={cap,cap,cap,cap},k[]={m,n,family,0,0,0,0,0};
    for(int i=0;i<5;i++)k[3+i]=atoi(argv[5+i]);
    if(n<2||n>5||family<0||family>3||cap<1||m<0)return 2;
    uint8_t data[256];for(int i=0;i<256;i++)data[i]=(uint8_t)(i*137+3);
    LfPlanSpanV2 span={data,256};int32_t r[2]={0};
    for(int rep=0;rep<5;rep++){
        double t[2];
        for(int j=0;j<2;j++){
            int mode=j^(rep&1);double start=ns();
            if(lf_plan_v2_mode(mode,n,f,caps,1,&span,3+n,k,1,&r[mode]))return 1;
            t[mode]=ns()-start;
        }
        if(r[0]!=r[1])return 3;
        /* Pair 0 warms up both paths. Process lifetime is not timed. */
        if(rep)printf("%d,%.0f,%.0f,%d\n",rep,t[0],t[1],r[0]);
    }
    return 0;
}
