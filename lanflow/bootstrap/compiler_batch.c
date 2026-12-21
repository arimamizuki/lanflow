/* A test-only process boundary for repeated direct frontend calls. Every
   invocation gets fresh arguments and a new arena. All compiler functions,
   the verifier inputs and the runtime library are built from real sources. */
#define LF_ARENA_STATS
#include "llvm_runtime.c"
#include "measure_process.h"

extern int32_t compile_one(int32_t, char **);
void batch_start(int32_t count, char **args) {
    b_args=b_group(B_ARRAY,count-1);
    for(int i=1;i<count;i++) b_args.items[i-1]=bt(args[i]);
}
int main(void) {
    char *names[]={"driver.lf","bad.lf","app.lf","broken.lf"};
    size_t total=0;
    for(int i=0;i<32;i++) {
        int index=i%4;
        char *args[]={"frontend",names[index],"--borrow","--locations",NULL};
        if(b_blocks || b_heap || b_idle || b_error || b_tasks || b_socks) return 2;
        int rc=compile_one(4,args);
        if(rc!=index%2 || b_error || b_tasks || b_socks) return 3;
        size_t reserved=0, used=0, requested=0;
        for(BBlock *p=b_blocks;p;p=p->prev) {
            reserved+=p->capacity;
            used+=p->capacity-p->left;
            requested+=p->requested;
        }
        total+=requested;
        long long before=resident();
        b_finish();
        b_args=bi(0);
        if(b_blocks || b_heap || b_idle) return 4;
        fprintf(stderr,"{\"iteration\":%d,\"input\":\"%s\",\"status\":%d,\"requested\":%zu,"
                "\"cumulative\":%zu,\"reserved\":%zu,\"used\":%zu,\"rss_before_release\":%lld,"
                "\"rss_after_release\":%lld,\"peak_rss\":%lld,\"handles\":%ld,\"retained_blocks\":0}\n",
                i,names[index],rc,requested,total,reserved,used,before,resident(),peak_rss(),handles());
    }
    return 0;
}
