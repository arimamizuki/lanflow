/* Reentrant pair test: linked with actual compiler-generated plan module.
   No source, relay, or sink callback is implemented in this file. */
#include "../lf_boot.h"
extern int32_t lf_plan_execute(int32_t *out);
#ifndef PLAN_COUNT
#define PLAN_COUNT 17
#endif
#ifndef PLAN_SUM
#define PLAN_SUM 476
#endif
static BV check_domain(BV unused, BV arg){
    (void)unused;(void)arg;
    for(int i=0;i<24;i++){
        int32_t snapshot[]={-1,-1,-1,-1};
        if(lf_plan_execute(snapshot)!=0 ||
           snapshot[0]!=PLAN_COUNT || snapshot[3]!=PLAN_SUM)return bi(0);
    }
    return bi(1);
}
int main(void){
    BV workers[4];
    for(int i=0;i<4;i++)workers[i]=b_launch(b_closure(check_domain,0));
    for(int i=0;i<4;i++)if(!b_await(workers[i]).i)return 1;
    b_status(bi(0));b_finish();
    printf("96 complete compiled plans: receives=%d, full i32 result=%d\n",PLAN_COUNT,PLAN_SUM);
    return 0;
}
