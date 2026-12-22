/* Paired functional test, not application code. oracle.h is generated
   from the threaded program running the same source and inputs. The only
   bridge is to the actual compiler-emitted callback/capacity tables. */
#include "../lf_boot.h"
#include "oracle.h"
extern int32_t probe_actual_plan(const uint8_t*,int32_t,int32_t*,int32_t*);
extern void lf_finish(void);
static BV run_cases(BV closure,BV unused){
    (void)unused;int phase=(int)closure.items[1].i;
    for(int r=0;r<4;r++)for(size_t j=0;j<CASE_COUNT;j++){
        const struct OracleCase *t=&cases[(j+(size_t)phase)%CASE_COUNT];
        int32_t k[SCALAR_COUNT],o[2]={-9,-10};
        k[0]=t->n;for(int i=1;i<SCALAR_COUNT;i++)k[i]=t->k;
        /* Keep independently allocated lifetimes, including a nonaligned
           base and an exact end (ASan redzone immediately after the span). */
        uint8_t *alloc=t->len?malloc((size_t)t->len+1):NULL;
        if(t->len && !alloc)return bi(0);
        uint8_t *p=alloc?alloc+1:NULL;if(p)memcpy(p,t->p,(size_t)t->len);
        int32_t st=probe_actual_plan(p,t->len,k,o);
        free(alloc);
        if(st || o[0]!=t->x || o[1]!=t->y){
            fprintf(stderr,"case %zu: status %d results %d,%d != %d,%d\n",j,st,o[0],o[1],t->x,t->y);
            return bi(0);
        }
    }
    return bi(1);
}
int main(void){
    BV jobs[4];for(int i=0;i<4;i++){BV f=b_closure(run_cases,1);f.items[1]=bi(i);jobs[i]=b_launch(f);}
    for(int i=0;i<4;i++)if(!b_await(jobs[i]).i)return 1;
    lf_finish();b_status(bi(0));b_finish();
    printf("%zu real generated invocations: two exact threaded-oracle results\n",16*CASE_COUNT);
    return 0;
}
