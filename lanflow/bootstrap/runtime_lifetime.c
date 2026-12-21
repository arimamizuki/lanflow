/* Sample only between batches, after all workers have joined. */
#define LF_ARENA_STATS
#include "lf_boot.h"
#include "measure_process.h"

static size_t capacity, used, requested, blocks;

static void sample(const char *phase, int epoch, int rounds) {
    capacity=used=requested=blocks=0;
    for(BBlock *p=b_blocks;p;p=p->prev) {
        blocks++;
        capacity+=p->capacity;
        used+=p->capacity-p->left;
        requested+=p->requested;
    }
    printf("{\"phase\":\"%s\",\"epoch\":%d,\"rounds\":%d,\"handles\":%ld,"
           "\"rss_bytes\":%lld,\"peak_rss_bytes\":%lld,\"blocks\":%zu,"
           "\"reserved\":%zu,\"used\":%zu,\"requested\":%zu}\n",
           phase,epoch,rounds,handles(),resident(),peak_rss(),blocks,capacity,used,requested);
    fflush(stdout);
    if(requested>used || used>capacity || b_tasks || b_error || b_socks) exit(3);
}

static BV work(BV captures, BV ignored) {
    (void)ignored;
    BV source=captures.items[1];
    return b_text_slice(source,bi(10),bi(42));
}

int main(int argc, char **argv) {
    b_start(argc,argv);
    if(argc>1 && !strcmp(argv[1],"fail")) {
        b_error="expected unhandled test error";
        return b_status(bi(0));
    }
    static char text[131073];
    memset(text,'q',sizeof(text)-1);
    BV input=bt(text);
    int cycles=argc>1 && !strcmp(argv[1],"short") ? 1 : 8;
    int rounds=cycles==1 ? 16 : 128;
    for(int epoch=0;epoch<cycles;epoch++){
        sample("start",epoch,0);
        BV first=bi(0);
        for(int i=0;i<rounds;i++){
            BV slice=b_text_slice(input,bi(0),bi(input.len));
            BV tiny=b_concat(bt("key"),b_int_to_text(bi(i)));
            if(slice.len!=131072 || slice.s[131071]!='q' || tiny.len<4) return 4;
            if(!i) first=slice;
            if((i+1)%(rounds/4)==0) sample("text",epoch,i+1);
        }
        BV tab=b_map();
        for(int i=0;i<rounds*64;i++) b_put(tab,bi(i),bi(i+1));
        for(int i=0;i<rounds*64;i++) if(b_at(tab,bi(i)).i!=i+1) return 5;
        sample("map",epoch,rounds*64);
        BV retained=bi(0);
        for(int i=0;i<rounds;i++){
            BV fn=b_closure(work,1);
            fn.items[1]=first;
            BV job=b_launch(fn);
            BV value=b_await(job);
            if(!i) retained=value;
            if(value.len!=32 || value.s[31]!='q') return 6;
        }
        if(retained.s[0]!='q' || first.s[131071]!='q') return 7;
        b_status(bi(0));
        sample("drained",epoch,rounds);
        b_finish();
        sample("released",epoch,rounds);
        if(blocks || b_heap || b_idle || capacity || used || requested) return 8;
    }
    return 0;
}
