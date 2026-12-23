/* Keep the seed algorithms as a separate oracle. The symbols under test
   are linked from the same object that the compiler and applications use. */
#ifdef LF_TEXT_AUDIT
/* Use one visible arena to audit both sets of allocations at exit. */
#include "llvm_runtime.c"
#else
#include "lf_boot.h"

extern void lf_start(int argc, char **argv);
extern void lf_finish(void);
extern BV *lf_text_contains(BV *, BV *);
extern int32_t lf_text_contains_word(BV *, BV *);
extern BV *lf_text_from_utf8(BV *);
#endif

static int decodes, searches;
static uint32_t state = UINT32_C(0x51c07e);
static uint32_t draw(void) {
    state = state * UINT32_C(1664525) + UINT32_C(1013904223);
    return state >> 8;
}

static void decode(const unsigned char *data, int size) {
    BV bytes = {B_BYTES, size, .s=(const char *)data};
    BV old = b_text_from_utf8(bytes);
    BV *out = lf_text_from_utf8(&bytes);
    if (!out || out->kind != old.kind || out->len != old.len || b_cmp(old,*out) ||
        out->items[0].kind != B_TEXT || out->items[0].s[out->items[0].len] ||
        (size && old.kind == B_OK && out->items[0].s == bytes.s)) {
        fprintf(stderr,"decode %d, size %d:",decodes,size);
        for (int i=0;i<size;i++) fprintf(stderr," %02x",data[i]);
        fputc('\n',stderr);
        exit(1);
    }
    decodes++;
}

static void contains(const char *text, const char *pattern) {
    BV x = bt(text), y = bt(pattern);
    BV old = b_text_contains(x,y);
    BV *out = lf_text_contains(&x,&y);
    if (!out || out->kind != B_BOOL || out->i != old.i || lf_text_contains_word(&x,&y) != old.i) {
        fprintf(stderr,"search %d: [%s] in [%s]\n",searches,pattern,text);
        exit(1);
    }
    searches++;
}

static void binary_word(char *out,int id) {
    while (id > 1) { *out++ = (id & 1) ? 'a' : 'b'; id >>= 1; }
    *out = 0;
}

int main(int argc,char **argv) {
    lf_start(argc,argv);
    unsigned char data[16] = {0};
    decode(data,0);
    for (int i=0;i<256;i++) {
        data[0]=(unsigned char)i;
        decode(data,1);
        for (int j=0;j<256;j++) {
            data[1]=(unsigned char)j;
            decode(data,2);
        }
    }
    static const unsigned char boundary[][4] = {
        {0xe0,0x9f,0x80}, {0xe0,0xa0,0x80}, {0xed,0x9f,0xbf}, {0xed,0xa0,0x80},
        {0xf0,0x8f,0xbf,0xbf}, {0xf0,0x90,0x80,0x80}, {0xf4,0x8f,0xbf,0xbf},
        {0xf4,0x90,0x80,0x80}, {0xf5,0x80,0x80,0x80}, {'x',0,'y','z'}
    };
    for (size_t i=0;i<sizeof boundary/sizeof boundary[0];i++)
        for (int n=1;n<=4;n++) decode(boundary[i],n);
    char x[256], y[128];
    for (int i=1;i<512;i++) {
        binary_word(x,i);
        for (int j=1;j<128;j++) { binary_word(y,j); contains(x,y); }
    }
    for (int i=0;i<10000;i++) {
        for (unsigned j=0;j<sizeof data;j++) data[j]=(unsigned char)draw();
        decode(data,(int)(draw()%sizeof data));
        int n=(int)(draw()%sizeof x), m=(int)(draw()%sizeof y);
        for (int j=0;j<n;j++) x[j]=(char)(1+draw()%255);
        for (int j=0;j<m;j++) y[j]=(char)(1+draw()%255);
        if (i%2 && n>=m) memcpy(y,x+draw()%(n-m+1),(size_t)m);
        x[n]=y[m]=0;
        contains(x,y);
    }
    memset(x,'a',sizeof x); memset(y,'a',sizeof y);
    x[255]=y[127]=0; y[126]='b';
    contains(x,y);
    x[254]='b';
    contains(x,y);
    printf("decodes=%d searches=%d\n",decodes,searches);
    lf_finish();
#ifdef LF_TEXT_AUDIT
    int blocks = 0;
    for (BBlock *p=b_blocks;p;p=p->prev) blocks++;
#endif
    b_finish();
#ifdef LF_TEXT_AUDIT
    printf("combined_blocks=%d after_cleanup=%d\n",blocks,b_blocks != NULL);
    if (b_blocks || b_heap || b_idle) return 2;
#endif
    return 0;
}
