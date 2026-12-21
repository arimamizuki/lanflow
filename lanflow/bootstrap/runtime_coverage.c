/* Observe every callback range. The reference checks each index exactly
   once, including ragged chunks, extreme endpoints and a shrinking team. */
#include "llvm_runtime.c"
#include <stdatomic.h>
#include "measure_process.h"

static _Atomic(unsigned) seen[4097];
static int32_t base,limit;
static BV *observe(BV *captures,BV *args) {
    (void)captures;
    int32_t a=args->items[0].i,b=args->items[1].i;
    if(a<base || b>limit || a>=b) abort();
    for(int32_t x=a;x<b;x++)
        if(atomic_fetch_add(&seen[x-base],1)) abort();
    return NULL;
}

int main(int argc,char **argv) {
    lf_start(argc,argv);
    long before=handles();
    const int team[]={1,2,4,8,12,32,3,1};
    const int size[]={1,0,7,127,128,513,4097};
    BV *fn=lf_closure(observe,NULL);
    int n=0;
    for(unsigned k=0;k<sizeof(team)/sizeof(team[0]);k++){
        for(unsigned j=0;j<sizeof(size)/sizeof(size[0]);j++){
            int len=size[j];
            base=j%2 ? INT32_MIN : INT32_MAX-len;
            limit=base+len;
            lf_parallel(fn,base,limit,team[k]);
            for(int i=0;i<len;i++)
                if(atomic_exchange(&seen[i],0)!=1) return 1;
            ++n;
        }
    }
    lf_finish();
    long after=handles();
    if(b_error || b_tasks || before<0 || after<0 || after>before+2) return 2;
    printf("ranges=%d before=%ld after=%ld rss=%lld peak=%lld\n",
           n,before,after,resident(),peak_rss());
    return 0;
}
