/* Independent single-threaded oracle. Never used to time LanFlow. */
#include <stdint.h>
#include <stdio.h>

int main(void) {
    for (int skew=0; skew<2; skew++) {
        uint32_t sum=0;
        for (uint32_t seed=1; seed<=2048; seed++) {
            uint32_t x=seed;
            int count=skew ? (seed<=256 ? 59392 : 1024) : 8192;
            while (count--) {
                x ^= x<<13;
                x ^= x>>17;
                x ^= x<<5;
            }
            sum+=x%32768u;
        }
        printf("%u ",(unsigned)sum);
    }
    printf("%d %d %d\n",65536,0,8191*8192/2);
    return 0;
}
