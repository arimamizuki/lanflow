#include <assert.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct BV BV;
struct BV { int32_t tag, n; union { int64_t v; BV *p; }; };
_Static_assert(sizeof(BV) == 16, "unsupported BV ABI");
extern BV *pair(BV *, int32_t, int32_t, BV *, int32_t, int32_t, BV *);
static int calls, falls;
static int64_t size;
static BV fallback, *fx[2], *fv[2];
static int fi[2];
void *lf_alloc(int64_t n) { calls++; size=n; return calloc(1,(size_t)n); }
BV *lf_with(BV *v, int32_t i, BV *x) {
    assert(falls<2); fv[falls]=v; fi[falls]=i; fx[falls++]=x; return &fallback;
}
int main(void) {
    BV a[5], b[3];
    BV outer={4,5,{.p=a}}, inner={4,3,{.p=b}}, leaf={0,0,{.v=-94}};
    for(int i=0;i<5;i++) for(int j=0;j<3;j++) {
        for(int k=0;k<5;k++) a[k]=(BV){0,0,{.v=60+k}};
        for(int k=0;k<3;k++) b[k]=(BV){0,0,{.v=90+k}};
        a[i]=inner; calls=0;
        BV *out=pair(&outer,5,i,&inner,3,j,&leaf);
        assert(calls==1 && falls==0 && size==16*(5+3+1));
        assert(out->tag==4 && out->n==5 && out->p!=a);
        BV nested=out->p[i];
        assert(nested.tag==4 && nested.n==3 && nested.p!=b);
        for(int k=0;k<5;k++) if(k!=i) assert(out->p[k].v==60+k);
        for(int k=0;k<3;k++) assert(nested.p[k].v==(k==j?-94:90+k) && b[k].v==90+k);
        assert(a[i].p==b);
        free(out);
    }
    calls=0;
    assert(pair(&outer,4,1,&inner,3,2,&leaf)==&fallback);
    assert(calls==0 && falls==2 && fv[0]==&inner && fi[0]==2 && fx[0]==&leaf);
    assert(fv[1]==&outer && fi[1]==1 && fx[1]==&fallback);
}
