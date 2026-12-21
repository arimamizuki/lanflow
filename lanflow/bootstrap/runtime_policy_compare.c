/* Old seed algorithms and scalar reference decisions, independent of the
   runtime object. Link only the compiled LanFlow library with this probe. */
#include "lf_boot.h"
#include <limits.h>

extern uint32_t lfcore_key_text(const BV *);
extern uint32_t lfcore_key_word(uint32_t);
extern uint32_t lfcore_key_wide(uint64_t);
extern uint32_t lfcore_map_capacity(uint32_t, uint32_t);
extern int32_t lfcore_partition(int32_t, int32_t, int32_t, int32_t);
extern int32_t lfcore_receive(int32_t, int32_t, int32_t);
extern int32_t lfcore_send_state(int32_t, int32_t, int32_t);
extern int32_t lfcore_ack_state(int32_t, int32_t);
extern int32_t lfcore_close_count(int32_t, int32_t);
extern int32_t lfcore_slice_bound(int32_t, int32_t);
extern int32_t lfcore_buffer_status(int32_t, int32_t);
extern int32_t lfcore_next_slot(int32_t, int32_t);
extern uint32_t lfcore_select_index(uint32_t, uint32_t, uint32_t);

static unsigned checks;
#define CHECK(expr) do { \
    if (!(expr)) { fprintf(stderr, "check=%u line=%d %s\n", checks, __LINE__, #expr); return 1; } \
    checks++; \
} while (0)

static uint32_t state = 117;
static uint32_t draw(void) {
    state = state * UINT32_C(1664525) + UINT32_C(1013904223);
    return state;
}

int main(void) {
    char text[128];
    for (unsigned i=0;i<16384;i++) {
        uint32_t word = i ? draw() : 0;
        uint64_t wide = (uint64_t)word << 32;
        if (i) wide |= draw();
        int n=(int)(i%sizeof text);
        for (int j=0;j<n;j++) text[j]=(char)(1+(draw()>>8)%255);
        text[n]=0;
        BV key=bt(text);
        CHECK(lfcore_key_text(&key) == b_hash(key));
        CHECK(lfcore_key_word(word) == b_hash(bu(word)));
        CHECK(lfcore_key_wide(wide) == b_hash(bu64(wide)));
    }
    CHECK(lfcore_map_capacity(0,0)==8);
    for (int i=3;i<=30;i++) {
        uint32_t cap=1u<<i, limit=cap-cap/4;
        CHECK(lfcore_map_capacity(limit-1,cap)==cap);
        CHECK(lfcore_map_capacity(limit,cap)==(i==30 ? 0 : cap*2));
    }
    const int32_t endpoints[]={INT32_MIN,-1001,-1,0,1,7,97,INT32_MAX};
    for (int a=0;a<8;a++) for (int b=a+1;b<8;b++) {
        int32_t lo=endpoints[a], hi=endpoints[b];
        int64_t length=(int64_t)hi-lo;
        for (int n=1;n<=32 && n<=length;n++) {
            int32_t last=lo;
            for (int i=0;i<=n;i++) {
                int32_t edge=lfcore_partition(lo,hi,i,n);
                CHECK(edge==lo+length*i/n);
                CHECK(!i || edge>last);
                last=edge;
            }
            CHECK(last==hi);
        }
    }
    for (int n=0;n<=64;n++) {
        for (int used=0;used<=(n?n:1);used++) {
            CHECK(lfcore_send_state(used,n,0)==(used<(n?n:1)));
            CHECK(lfcore_send_state(used,n,1)==-1);
            CHECK(lfcore_close_count(used,n)==(n?used:0));
        }
        for (int i=0;i<(n?n:1);i++) {
            CHECK(lfcore_next_slot(i,n)==(i+1>=n ? 0 : i+1));
            if (!n) continue;
            for (uint32_t j=0;j<5;j++) {
                uint32_t round = j==0 ? UINT32_MAX : j==1 ? 0 : draw();
                CHECK(lfcore_select_index(round,i,n)==((round%(uint32_t)n)+i)%(uint32_t)n);
            }
        }
    }
    for (int c=0;c<=2;c++) for(int closed=0;closed<=1;closed++) for (int cancel=0;cancel<=1;cancel++)
        CHECK(lfcore_receive(c,closed,cancel)==(c?1:(closed||cancel?-1:0)));
    for (int done=0;done<=1;done++) for (int closed=0;closed<=1;closed++)
        CHECK(lfcore_ack_state(done,closed)==(done?1:(closed?-1:0)));
    for (int i=0;i<8;i++) {
        int k=endpoints[i];
        for (int j=3;j<8;j++) {
            int n=endpoints[j];
            CHECK(lfcore_slice_bound(k,n)==(k<0?0:k>n?n:k));
        }
        for (int present=0;present<=1;present++)
            CHECK(lfcore_buffer_status(k,present)==(k<0?-1:(!present&&k?-2:0)));
    }
    printf("policy_checks=%u\n",checks);
    return 0;
}
