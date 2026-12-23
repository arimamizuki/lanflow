/* Runtime-contract test; selects the private constructor explicitly. The
   submitted compiler is not assumed to have a proof for arbitrary maps. */
#define LF_ARENA_STATS 1
#include "llvm_runtime.c"
#include <assert.h>
#include <inttypes.h>
static size_t request_bytes(void) {
    size_t n=0;for(BBlock *p=b_blocks;p;p=p->prev)n+=p->requested;return n;
}
static BV odd_worker(BV captures,BV ignored) {
    (void)ignored;
    BV *v=lf_private_map(); int salt=captures.items[1].i;
    for(int i=0;i<9000;i++)b_put(*v,bi(i),bi(i+salt));
    BV val;
    for(int i=0;i<9000;i+=31){BV k=bi(i);lf_map_read_into(v,&k,&val);assert(val.i==i+salt);}
    return bi(salt);
}
int main(int argc,char **argv) {
    b_start(argc,argv);
    BV k=bi(7), value=b_group(B_RECORD,1), m=*lf_private_map();
    value.items[0]=bi(123);b_put(m,k,value);
    if(argc==2 && !strcmp(argv[1],"missing")){BV bad=bi(6),out=bi(99);lf_map_read_into(&m,&bad,&out);return 1;}
    BV plain=*lf_map(), saved=b_index_ref(m,k,1), out=bi(0), alias=m;
    for(int i=0;i<65536;i++)if(i!=7){b_put(m,bi(i),bi(i+3));b_put(plain,bi(i),bi(-i));}
    assert(!lf_pm_owner(plain.dict));
    LFPrivateMap *o=lf_pm_owner(m.dict);
    assert(o && o->owned==m.dict->entries && o->bytes_released>0);
    assert(o->bytes_allocated-o->bytes_released==(uint64_t)m.dict->cap*sizeof(BSlot));
    assert(o->peak_bytes==(uint64_t)3*m.dict->cap/2*sizeof(BSlot));
    lf_map_read_into(&alias,&k,&alias);
    assert(alias.items==value.items && alias.items[0].i==123);
    BV ka=k;lf_map_read_into(&m,&ka,&ka);assert(ka.items==value.items);
    assert(b_load(saved).items==value.items); b_store(saved,bi(919));
    lf_map_read_into(&m,&k,&out);assert(out.i==919 && alias.items[0].i==123);
    size_t a=request_bytes();
    for(int i=0;i<100000;i++){BV ix=bi(i&65535);lf_map_read_into(&m,&ix,&out);assert(out.i==((i&65535)==7?919:(i&65535)+3));}
    assert(request_bytes()==a);
    for(int i=0;i<100000;i++){BV ix=bi(i&65535);BV *legacy=lf_at(&m,&ix);assert(legacy->i==((i&65535)==7?919:(i&65535)+3));}
    assert(request_bytes()-a==100000*sizeof(BV));
    printf("slots allocated=%"PRIu64" retired=%"PRIu64" current=%"PRIu64" growth_peak=%"PRIu64"; map read x100000 arena request old=%zu new=0\n",o->bytes_allocated,o->bytes_released,o->bytes_allocated-o->bytes_released,o->peak_bytes,request_bytes()-a);
    BV tasks[4];for(int i=0;i<4;i++){BV f=b_closure(odd_worker,1);f.items[1]=bi(i*7);tasks[i]=b_launch(f);}
    for(int i=0;i<4;i++)assert(b_await(tasks[i]).i==i*7);
    b_status(bi(0)); b_finish();
    for(int i=0;i<256;i++)assert(!atomic_load(&lf_pm_heads[i]));
    assert(!b_blocks);puts("map ownership + alias + independent threaded cleanup OK");
    return 0;
}

