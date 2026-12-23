/* Generic sparse 32-bit-addressed byte buffer, not an x86 emulator. No page
   translation, instruction dispatch, guest mode, register or device behavior.
   hb_load copies unmodified bytes at a caller-specified offset from a flat file.
   Missing blocks read as zero. Per-process, single-thread; discarded on exit. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
enum { S=16, N=65536 };
static unsigned char *block[N];
static FILE *in;
static unsigned char *wblock(uint64_t a) {
    unsigned i=(unsigned)(a>>S);
    if(!block[i]) block[i]=calloc(N,1);
    return block[i];
}
bool hb_load(uint64_t addr,int32_t size,int32_t off) {
    if(addr>UINT32_MAX || size<0 || off<0 || (uint64_t)size>UINT64_C(0x100000000)-addr)return false;
    if(!in) {const char *path=getenv("LANFLOW_RAM_BLOB");if(!path)return false;in=fopen(path,"rb");if(!in)return false;}
    if(fseek(in,off,SEEK_SET))return false;
    while(size) {unsigned lo=(unsigned)addr&(N-1), n=N-lo;if(n>(unsigned)size)n=(unsigned)size;
        unsigned char *b=wblock(addr);if(!b || fread(b+lo,1,n,in)!=n)return false;
        size-=(int)n;addr+=n;
    }
    return true;
}
int32_t hb_get(uint64_t a) {
    if(a>UINT32_MAX)return -1;const unsigned char *b=block[a>>S];return b?b[(unsigned)a&(N-1)]:0;
}
void hb_set(uint64_t a,int32_t v) {
    if(a>UINT32_MAX || (unsigned)v>255u)abort();
    unsigned char *b=block[a>>S];if(!b && !v)return;if(!b)b=wblock(a);
    if(!b)abort();b[(unsigned)a&(N-1)]=(unsigned char)v;
}

/* Optional observation-only generic binary pair sink; no model feedback. */
static void hb_save(void) {
    const char *o=getenv("LANFLOW_RAM_SAVE"),*aa=getenv("LANFLOW_RAM_START"),*nn=getenv("LANFLOW_RAM_SIZE");
    if(!o || !*o || !aa || !nn)return;
    uint64_t a=strtoull(aa,0,0),len=strtoull(nn,0,0);
    if(a>UINT32_MAX || len>1048576 || a+len>UINT64_C(0x100000000))abort();
    FILE *out=fopen(o,"wb");if(!out)abort();
    while(len--){if(fputc(hb_get(a++),out)==EOF)abort();} if(fclose(out))abort();
}
void hb_trace(uint64_t a,uint64_t b) {
    static int checked; static FILE *f;
    if(!checked){checked=1;atexit(hb_save);const char *p=getenv("LANFLOW_PC_TRACE");if(p && *p){f=fopen(p,"wb");if(!f)abort();}}
    if(f){uint64_t pair[2]={a,b};if(fwrite(pair,sizeof(pair),1,f)!=1)abort();}
}

#include "snapshot.inc"
