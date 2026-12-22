#include "step_domain.h"
#include <stdio.h>
enum { SMODE=4,NWORDS=5,TAKEN=6,FAILAT=7,CLOSED_ACK=8,WORDCOUNT=9 };
static int32_t source(int32_t *f,int32_t ev,int32_t value){
    (void)value;
    if(ev==LD_SENT)f[0]++;else if(ev==LD_CLOSED)f[CLOSED_ACK]++;
    else if(ev!=LD_POLL)return -1;
    if(f[FAILAT] && f[0]==f[FAILAT]){b_error="producer failure";return -1;}
    if(f[0]>=f[NWORDS])return f[SMODE] && !f[CLOSED_ACK]?LD_CLOSE:LD_DONE;
    f[2]=f[0]+11;return LD_SEND;
}
static int32_t relay(int32_t *f,int32_t ev,int32_t v){
    if(ev==LD_RECEIVED){
        if(f[1])return -1;
        f[TAKEN]++;f[1]=1;f[2]=v*3+7;
    }else if(ev==LD_SENT){
        if(!f[1])return -1;
        f[0]++;f[1]=0;
    }else if(ev!=LD_POLL)return -1;
    if(f[0]==f[NWORDS])return LD_DONE;
    return f[1]?LD_SEND:LD_RECV;
}
static int32_t sink(int32_t *f,int32_t ev,int32_t v){
    if(ev==LD_RECEIVED){
        if(f[0]<f[NWORDS]){
            if(v!=(f[0]+11)*3+7){b_error="incorrect FIFO";return -1;}
        }else if(v!=0){b_error="closed receive was not zero";return -1;}
        f[0]++;
    }else if(ev!=LD_POLL)return -1;
    if(f[FAILAT] && f[0]==f[FAILAT]){b_error="consumer failure";return -1;}
    return f[0]==f[NWORDS]+1?LD_DONE:LD_RECV;
}
static int simple(int c,int quantum){
    int32_t a[WORDCOUNT]={0},b[WORDCOUNT]={0},z[WORDCOUNT]={0};
    a[NWORDS]=b[NWORDS]=z[NWORDS]=257;a[SMODE]=1;
    int caps[]={c,c+1};
    LfStepDesc d[]={{source,a,0,1},{relay,b,0,1},{sink,z,0,1}};
    LfStepResult r=ld_run(d,3,caps,quantum);
    return r.status==LD_RAN && !r.error && a[0]==257 && a[CLOSED_ACK]==1 &&
           b[0]==257 && b[TAKEN]==257 && !b[1] && z[0]==258;
}
static int32_t finish_now(int32_t *f,int32_t ev,int32_t v){
    (void)ev;(void)v;f[0]++;return LD_DONE;
}
static int32_t invalid(int32_t *f,int32_t ev,int32_t v){
    (void)f;(void)ev;(void)v;return LD_SEND; /* no output on sink */
}
static int32_t sink_fails(int32_t *f,int32_t ev,int32_t v){
    (void)f;(void)ev;(void)v;b_error="sink stopped";return -1;
}
static BV worker(BV f,BV arg){
    (void)f;(void)arg;b_error="caller sentinel";
    int ok=simple(3,7) && !strcmp(b_error,"caller sentinel");
    b_error=NULL;return bi(ok);
}
int main(void){
    for(int c=1;c<=8;c++)for(int q=1;q<=17;q+=4)if(!simple(c,q))return 1;
    int32_t a[WORDCOUNT]={0},b[WORDCOUNT]={0},z[WORDCOUNT]={0};
    LfStepDesc d[]={{source,a,0,1},{relay,b,0,1},{sink,z,0,1}};
    int caps[]={1,1};
    a[NWORDS]=b[NWORDS]=z[NWORDS]=999;z[FAILAT]=4;
    LfStepResult r=ld_run(d,3,caps,64);
    /* At most one pending uncommitted relay value and bounded queues.
       LD_SENT may not acknowledge a failed operation. */
    if(r.status!=LD_RAN || !r.error || strcmp(r.error,"consumer failure") ||
       b[TAKEN]!=b[0]+1 || b[1]!=1 || z[0]!=4 || a[0]<b[TAKEN] ||
       a[0]-b[TAKEN]>1 || b[0]-z[0]>1 || b_error)return 2;
    const unsigned flags[]={LD_CANCEL,LD_SELECT,LD_OBSERVABLE,LD_MAY_BLOCK,LD_ESCAPES};
    memset(a,0,sizeof(a));memset(b,0,sizeof(b));memset(z,0,sizeof(z));
    for(size_t i=0;i<sizeof(flags)/sizeof(*flags);i++){
        d[2].disallowed=flags[i];r=ld_run(d,3,caps,4);
        if(r.status!=LD_UNSUPPORTED || a[0] || a[2] || b[TAKEN] || z[0])return 3;
    }
    d[2].disallowed=0;caps[1]=0;
    if(ld_run(d,3,caps,4).status!=LD_UNSUPPORTED)return 4;
    caps[1]=1;d[2].frame=b;
    if(ld_run(d,3,caps,4).status!=LD_UNSUPPORTED || a[2])return 10;
    d[2].frame=z;a[NWORDS]=100;d[1].step=sink_fails;d[0].caught_send=0;
    r=ld_run(d,2,caps,1);
    if(r.status!=LD_FATAL_SEND || !r.error || strcmp(r.error,"sink stopped") || a[0]!=1)return 5;
    /* Early-success consumer does not close its input. Returning STALLED
       is a diagnostic only, not permission to replay or claim completion. */
    memset(a,0,sizeof(a));a[NWORDS]=3;d[1].step=finish_now;
    if(ld_run(d,2,caps,3).status!=LD_STALLED || a[0]!=1)return 6;
    d[1].step=invalid;
    if(ld_run(d,2,caps,3).status!=LD_BAD_STEP)return 7;
    /* Sink fails first. The middle stage still holds its received item;
       source gets its next turn and independently fails after publication
       #2. Join order must prefer source, not the first discovered failure. */
    memset(a,0,sizeof(a));memset(b,0,sizeof(b));memset(z,0,sizeof(z));
    a[NWORDS]=b[NWORDS]=3;a[FAILAT]=2;caps[0]=3;
    d[0].caught_send=1;d[1].step=relay;d[2].step=sink_fails;
    b_error="outside";
    r=ld_run(d,3,caps,1);
    if(r.status!=LD_RAN || !r.error || strcmp(r.error,"producer failure") ||
       a[0]!=2 || !b_error || strcmp(b_error,"outside"))return 8;
    b_error=NULL;
    BV jobs[4];
    for(int i=0;i<4;i++)jobs[i]=b_launch(b_closure(worker,0));
    for(int i=0;i<4;i++)if(!b_await(jobs[i]).i)return 9;
    b_status(bi(0));b_finish();puts("closed step domain: FIFO/backpressure/failure/TLS/fallback");return 0;
}
