/* Shared clock, output buffer and sqrt bridge. No scene or ray logic here. */
#include "../../bootstrap/lf_boot.h"
#include "../../bootstrap/measure_process.h"
#include <inttypes.h>
#include <math.h>

static uint64_t tick(void) {
#ifdef _WIN32
    LARGE_INTEGER n,f;
    QueryPerformanceCounter(&n);
    QueryPerformanceFrequency(&f);
    uint64_t t=(uint64_t)n.QuadPart, hz=(uint64_t)f.QuadPart;
    return (t/hz)*UINT64_C(1000000000)+(t%hz)*UINT64_C(1000000000)/hz;
#else
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000+(uint64_t)t.tv_nsec;
#endif
}

static uint64_t start,ready;
static unsigned char image[160*100];
void rt_begin(void) { start=tick(); }
void rt_ready(void) { ready=tick(); }
double rt_sqrt(double x) { return sqrt(x); }
void rt_put(int32_t i,int32_t v) {
    if ((unsigned)i>=sizeof(image) || v<1 || v>255) abort();
    image[i]=(unsigned char)v;
}
void rt_end(void) {
    uint64_t rendered=tick();
    if(memchr(image,0,sizeof image)) abort();
    uint64_t writing=tick();
    FILE *file=fopen("frame.pgm","wb");
    if(!file || fprintf(file,"P5\n160 100\n255\n")<0 ||
        fwrite(image,1,sizeof image,file)!=sizeof image || fclose(file)) abort();
    uint64_t done=tick();
    printf("{\"start_ns\":%" PRIu64 ",\"build_ns\":%" PRIu64 ",\"render_ns\":%" PRIu64
           ",\"check_ns\":%" PRIu64 ",\"write_ns\":%" PRIu64 ",\"end_ns\":%" PRIu64
           ",\"rss_bytes\":%lld,\"peak_bytes\":%lld,\"handles\":%ld}\n",
           start,ready-start,rendered-ready,writing-rendered,done-writing,done,
           resident(),peak_rss(),handles());
}
