/* Stable pointer ABI for the direct LLVM backend. Compiler logic lives in
   lanflow_front.lf. Values have the same invocation lifetime as lf_boot.h. */
#include "lf_boot.h"
static BV *box(BV value) {
    BV *p = b_alloc(1, sizeof *p);
    *p = value;
    return p;
}
void lf_start(int argc, char **argv) { b_start(argc, argv); }
BV *lf_int(int32_t x) { return box(bi(x)); }
BV *lf_bool(int32_t x) { return box(bb(x)); }
int32_t lf_scalar(BV *v) { return v->i; }
BV *lf_text(const char *s) { return box(bt(s)); }
BV *lf_concat(BV *a, BV *b) { return box(b_concat(*a,*b)); }
int32_t lf_compare(BV *a, BV *b) { return b_cmp(*a,*b); }
BV *lf_array(int32_t n) { return box(b_group(B_ARRAY,n)); }
BV *lf_record(int32_t n) { return box(b_group(B_RECORD,n)); }
void lf_init(BV *v,int32_t i,BV *x) {
    if(i<0 || i>=v->len) b_fail("invalid field");
    v->items[i] = *x;
}
BV *lf_field(BV *v,int32_t i) {
    if(i<0 || i>=v->len) b_fail("invalid field");
    return &v->items[i];
}
BV *lf_with(BV *v,int32_t i,BV *x) { return box(b_with(*v,i,*x)); }
BV *lf_map(void) { return box(b_map()); }
void lf_put(BV *v,BV *k,BV *x) { b_put(*v,*k,*x); }
BV *lf_at(BV *v,BV *k) { return box(b_at(*v,*k)); }
BV *lf_program_args(void) { return &b_args; }
BV *lf_file_cap(void) { return box(b_file_cap()); }
BV *lf_read_file(BV *cap,BV *path) { return box(b_read_file(*cap,*path)); }
BV *lf_unwrap(BV *x) { return box(b_must(*x)); }
BV *lf_is_ok(BV *x) { return box(b_is_ok(*x)); }
BV *lf_map_contains(BV *x,BV *k) { return box(b_map_contains(*x,*k)); }
BV *lf_len(BV *x) { return box(b_len(*x)); }
BV *lf_text_len(BV *x) { return box(b_text_len(*x)); }
BV *lf_text_byte_at(BV *x,BV *i) { return box(b_text_byte_at(*x,*i)); }
BV *lf_text_contains(BV *x,BV *part) { return box(b_text_contains(*x,*part)); }
BV *lf_text_slice(BV *x,BV *a,BV *b) { return box(b_text_slice(*x,*a,*b)); }
BV *lf_int_to_text(BV *x) { return box(b_int_to_text(*x)); }
BV *lf_bytes_from_text(BV *x) { return box(b_bytes_from_text(*x)); }
BV *lf_bytes_at(BV *x,BV *i) { return box(b_bytes_at(*x,*i)); }
BV *lf_bytes_len(BV *x) { return box(b_bytes_len(*x)); }
void lf_print(BV *x) { b_print(*x); }

// Lifted functions use a pointer-only ABI, including across worker threads.
typedef BV *(*LFBody)(BV *,BV *);
typedef struct { LFBody body; BV captures; } LFClosure;
static BV lf_dispatch(BV f,BV args) {
    LFClosure *code=f.items[1].ptr;
    BV *result=code->body(&code->captures,&args);
    return result ? *result : bi(0);
}
BV *lf_closure(LFBody body,BV *captures) {
    BV f=b_closure(lf_dispatch,1);
    LFClosure *code=b_alloc(1,sizeof *code);
    code->body=body;
    code->captures=captures ? *captures : bi(0);
    f.items[1].ptr=code;
    return box(f);
}
BV *lf_invoke(BV *f,BV *args) { return box(b_invoke(*f,*args)); }
static BV lf_task(BV env,BV unused) {
    (void)unused;
    return b_invoke(env.items[1],env.items[2]);
}
BV *lf_launch(BV *fn,BV *args) {
    BV task=b_closure(lf_task,2);
    task.items[1]=*fn;
    task.items[2]=args ? *args : bi(0);
    return box(b_launch(task));
}
BV *lf_await(BV *f) { return box(b_await(*f)); }
void lf_finish(void) { (void)b_status(bi(0)); }
BV *lf_channel(BV *n) { return box(b_channel(*n)); }
BV *lf_send(BV *q,BV *x) { b_send(*q,*x);return NULL; }
BV *lf_recv(BV *q) { return box(b_recv(*q)); }
BV *lf_close(BV *q) { b_close(*q);return NULL; }

// Share one locked cell across all copies of a handle.
BV *lf_atomic(BV *v) { return box(b_cell(*v)); }
BV *lf_atomic_load(BV *v) {
    b_lock(); BV x=v->items[0]; b_unlock(); return box(x);
}
BV *lf_atomic_store(BV *v,BV *x) {
    b_lock(); v->items[0]=*x; b_unlock(); return NULL;
}
BV *lf_atomic_add(BV *v,BV *delta) {
    b_lock();
    BV old=v->items[0];
    v->items[0]=bi((int32_t)((uint32_t)old.i+(uint32_t)delta->i));
    b_unlock();
    return box(old);
}
BV *lf_mutex(BV *v) { return lf_atomic(v); }
BV *lf_mutex_get(BV *v) { return lf_atomic_load(v); }
BV *lf_mutex_set(BV *v,BV *x) { return lf_atomic_store(v,x); }

// Each worker receives a disjoint half-open subrange. Widen before subtracting
// so ranges crossing zero are safe even near the Int32 limits.
void lf_parallel(BV *fn,int32_t lo,int32_t hi,int32_t workers) {
    if(workers<1 || workers>32)b_fail("invalid parallel worker count");
    int64_t length=(int64_t)hi-lo;
    if(length<=0)return;
    if(length<workers)workers=(int32_t)length;
    BV *jobs[32];
    for(int i=0;i<workers;i++){
        BV args=b_group(B_ARRAY,2);
        args.items[0]=bi((int32_t)(lo+length*i/workers));
        args.items[1]=bi((int32_t)(lo+length*(i+1)/workers));
        jobs[i]=lf_launch(fn,&args);
    }
    for(int i=0;i<workers;i++)(void)b_await(*jobs[i]);
}
BV *lf_some(BV *v) { return box(b_some(*v)); }
BV *lf_none(void) { return box(b_none()); }
BV *lf_ok(BV *v) { return box(b_ok(*v)); }
BV *lf_err(BV *v) { return box(b_err(*v)); }
BV *lf_is_some(BV *v) { return box(b_is_some(*v)); }
BV *lf_map_get(BV *v,BV *key) { return box(b_map_get(*v,*key)); }
BV *lf_try_unwrap(BV *v) { return box(b_unwrap(*v)); }
int32_t lf_pending(void) { return b_error!=NULL; }
BV *lf_catch(void) {
    const char *msg=b_error;
    b_error=NULL;
    return box(bt(msg));
}
BV *lf_float(double v) { return box(bf(v)); }
double lf_double(BV *v) { return v->f; }
double lf_parse_float(BV *literal) { return strtod(literal->s,NULL); }

static BV lf_stage_task(BV env,BV unused) {
    (void)unused;
    BV args=env.items[2];
    BV result=b_invoke(env.items[1],args);
    for(int i=env.items[3].i;i<env.items[4].i;i++) b_close(args.items[i]);
    return result;
}
BV *lf_stage(BV *fn,BV *args,int32_t start,int32_t end) {
    BV task=b_closure(lf_stage_task,4);
    task.items[1]=*fn;
    task.items[2]=*args;
    task.items[3]=bi(start);
    task.items[4]=bi(end);
    return box(b_launch(task));
}
BV *lf_bytes_slice(BV *v,BV *lo,BV *hi) { return box(b_bytes_slice(*v,*lo,*hi)); }
BV *lf_cell(BV *v) { return box(b_cell(*v)); }
BV *lf_access(BV *v,int32_t mode) { return box(b_access(*v,mode)); }
BV *lf_load(BV *v) { return box(b_load(*v)); }
void lf_store(BV *v,BV *x) { b_store(*v,*x); }
BV *lf_member_ref(BV *v,int32_t key,int32_t mode) { return box(b_member_ref(*v,key,mode)); }
BV *lf_index_ref(BV *v,BV *key,int32_t mode) { return box(b_index_ref(*v,*key,mode)); }
BV *lf_text_from_utf8(BV *v) { return box(b_text_from_utf8(*v)); }
BV *lf_write_file(BV *cap,BV *path,BV *value) { return box(b_write_file(*cap,*path,*value)); }
