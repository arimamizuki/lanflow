/* Timing and operating system counters only. LanFlow supplies the workload. */
#include "../../bootstrap/lf_boot.h"
#include "../../bootstrap/measure_process.h"
#include <inttypes.h>

static uint64_t tick(void) {
#ifdef _WIN32
    LARGE_INTEGER n,f;
    QueryPerformanceCounter(&n);
    QueryPerformanceFrequency(&f);
    uint64_t t=(uint64_t)n.QuadPart, hz=(uint64_t)f.QuadPart;
    return (t/hz)*UINT64_C(1000000000)+(t%hz)*UINT64_C(1000000000)/hz;
#else
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return (uint64_t)t.tv_sec*1000000000+(uint64_t)t.tv_nsec;
#endif
}

static int mode, sample, lanes;
static uint64_t start, events[8192];
void measure_begin(int32_t m,int32_t iteration,int32_t workers) {
    mode=m;sample=iteration;lanes=workers;
    memset(events,0,sizeof events);
    start=tick();
}
void mark_start(int32_t i) {
    if((unsigned)i>=(unsigned)lanes) abort();
    events[i]=tick()-start;
}
void mark_send(int32_t i) {
    if((unsigned)i>=8192) abort();
    events[i]=tick();
}
void mark_received(int32_t i) {
    if((unsigned)i>=8192 || !events[i]) abort();
    events[i]=tick()-events[i];
}
void measure_end(int32_t check) {
    uint64_t elapsed=tick()-start;
    int count=mode==4?8192:mode==3?lanes:0;
    printf("{\"sample\":%d,\"ns\":%" PRIu64 ",\"checksum\":%d,\"peak_bytes\":%lld,"
           "\"handles\":%ld,\"rss_bytes\":%lld,\"latency_ns\":[",
           sample,elapsed,check,peak_rss(),handles(),resident());
    for(int i=0;i<count;i++) printf("%s%" PRIu64,i?",":"",events[i]);
    puts("]}");
}
