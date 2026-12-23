/* Minimal C runtime for the direct LLVM backend.
   Value boxing, unboxing, record/array/option/result construction, field/byte
   access, text/bytes/array/map length, and basic reference projections are
   emitted directly as LLVM IR using the 16-byte BV layout verified below.
   The direct build links the LanFlow standard library into this object.
   The standalone C path remains available for bootstrap comparisons. */
#define LF_DIRECT_PRIVATE_MAPS 1
#include "lf_boot.h"
#include <stdatomic.h>
#if defined(__linux__)
#include <linux/futex.h>
#include <sys/syscall.h>
#include <errno.h>
/* Strict C11 feature profiles need not expose the GNU syscall prototype. */
extern long syscall(long, ...);
#endif

_Static_assert(sizeof(BV) == 16, "BV must be 16 bytes");
_Static_assert(offsetof(BV, kind) == 0, "BV.kind offset");
_Static_assert(offsetof(BV, len) == 4, "BV.len offset");
_Static_assert(offsetof(BV, i) == 8, "BV.i offset");
_Static_assert(offsetof(BV, u64) == 8, "BV.u64 offset");
_Static_assert(offsetof(BV, f) == 8, "BV.f offset");
_Static_assert(offsetof(BV, ptr) == 8, "BV.ptr offset");
_Static_assert(offsetof(BD, count) == 4, "BD.count offset");
_Static_assert(B_INT == 0 && B_BOOL == 1 && B_TEXT == 2 && B_BYTES == 3
    && B_RECORD == 4 && B_ENUM == 5 && B_ARRAY == 6 && B_MAP == 7
    && B_OK == 8 && B_ERR == 9 && B_REF == 10 && B_MUT == 11
    && B_FLOAT == 12 && B_UINT == 16 && B_UINT64 == 18, "BV kind tags");

static BV *box(BV value) {
    BV *p = b_alloc(1, sizeof *p);
    *p = value;
    return p;
}

void *lf_alloc(int64_t bytes) {
    if (bytes <= 0) bytes = 1;
    if ((uint64_t)bytes > SIZE_MAX) b_fail("allocation overflow");
    return b_alloc(1, (size_t)bytes);
}
#ifdef LF_PARALLEL_POOL
static void lf_pool_stop(void);
#endif
void lf_start(int argc, char **argv) {
    b_start(argc, argv);
#ifdef LF_PARALLEL_POOL
    if (atexit(lf_pool_stop)) b_fail("pool cleanup failed");
#endif
}
void lf_finish(void) {
    (void)b_status(bi(0));
#ifdef LF_PARALLEL_POOL
    lf_pool_stop();
#endif
}
BV *lf_program_args(void) { return &b_args; }

BV *lf_concat(BV *a, BV *b) { return box(b_concat(*a, *b)); }
int32_t lf_compare(BV *a, BV *b) { return b_cmp(*a, *b); }
#ifdef LF_STDLIB
extern int32_t lfcore_contains(const BV *, const BV *);
extern int32_t lfcore_utf8_error(const BV *);
int32_t lf_text_contains_word(BV *x, BV *part) { return lfcore_contains(x,part); }
static BV checked_text(BV value) {
    int32_t error = lfcore_utf8_error(&value);
    if (error) return b_err(bt(error == 1 ? "NUL byte" : "invalid UTF-8"));
    return b_ok(b_text_slice(value, bi(0), bi(value.len)));
}
#else
int32_t lf_text_contains_word(BV *x, BV *part) { return b_text_contains(*x, *part).i; }
static BV checked_text(BV value) { return b_text_from_utf8(value); }
#endif
/* Preserve boxed entry points for programs built by previous compilers. */
BV *lf_text_contains(BV *x, BV *part) { return box(bb(lf_text_contains_word(x,part))); }
BV *lf_text_slice(BV *x, BV *a, BV *b) { return box(b_text_slice(*x, *a, *b)); }
BV *lf_text_split(BV *x, BV *sep) { return box(b_text_split(*x, *sep)); }
BV *lf_text_replace(BV *x, BV *old_s, BV *new_s) { return box(b_text_replace(*x, *old_s, *new_s)); }
BV *lf_text_join(BV *parts, BV *sep) { return box(b_text_join(*parts, *sep)); }
BV *lf_int_to_text(BV *x) { return box(b_int_to_text(*x)); }
BV *lf_text_from_utf8(BV *v) { return box(checked_text(*v)); }
/* Foreign Text returns are borrowed NUL-terminated UTF-8. Validate and copy
   immediately, including when the C implementation reuses a static buffer. */
BV *lf_external_text(const char *s) {
    if (!s) {
        b_error = "null Text from C";
        return box(bt(""));
    }
    BV result = checked_text(bt(s));
    if (result.kind != B_OK) {
        b_error = result.items[0].s;
        return box(bt(""));
    }
    return box(result.items[0]);
}

/* Borrow C's data only until copied. A zero-size result may have no data. */
BV *lf_external_bytes(const unsigned char *data, int32_t n) {
#ifdef LF_STDLIB
    int status = lfcore_buffer_status(n, data != NULL);
#else
    int status = n < 0 ? -1 : (n && !data ? -2 : 0);
#endif
    if (status) {
        b_error = status == -1 ? "invalid Bytes length from C" : "null Bytes from C";
        n = 0;
    }
    if (!n) return box(b_bytes_from_text(bt("")));
    char *copy = b_alloc((size_t)n + 1, 1);
    memcpy(copy, data, (size_t)n);
    copy[n] = 0;
    return box((BV){B_BYTES, n, .s=copy});
}

/* Only a compiler proving thread-private mutation for the map's whole
   lifetime may opt in. Ordinary map ABI, BV/BD layout and old binaries stay
   unchanged. No supported API exports a hash-slot address. Indexed loans
   retain (map,key) and reads return shallow BV copies. The registry is
   invocation-owned; nodes stay valid until tasks have joined. */
typedef struct LFPrivateMap {
    BD dict;
    BSlot *owned;
    struct LFPrivateMap *next;
#ifdef LF_ARENA_STATS
    uint64_t bytes_allocated, bytes_released, peak_bytes;
#endif
} LFPrivateMap;
static _Atomic(LFPrivateMap *) lf_pm_heads[256];
static size_t lf_pm_bucket(const BD *d) {
    uintptr_t k=(uintptr_t)d; return ((k>>4)^(k>>12))&255u;
}
static inline LFPrivateMap *lf_pm_owner(BD *d) {
    LFPrivateMap *o=atomic_load_explicit(&lf_pm_heads[lf_pm_bucket(d)],memory_order_acquire);
    while(o && &o->dict!=d)o=o->next;
    return o;
}
BV *lf_private_map(void) {
    LFPrivateMap *o=b_alloc(1,sizeof(*o));
    _Atomic(LFPrivateMap *) *head=&lf_pm_heads[lf_pm_bucket(&o->dict)];
    LFPrivateMap *p=atomic_load_explicit(head,memory_order_acquire);
    do {o->next=p;} while(!atomic_compare_exchange_weak_explicit(head,&p,o,
                                        memory_order_acq_rel,memory_order_acquire));
    return box((BV){B_MAP,0,.dict=&o->dict});
}
static inline int b_private_map_grow(BD *d,uint32_t capacity) {
    LFPrivateMap *o=lf_pm_owner(d);
    if(!o)return 0; /* Unknown or uncertified map: old path. */
    if(SIZE_MAX/capacity<sizeof(BSlot))b_fail("allocation overflow");
    BSlot *entries=calloc(capacity,sizeof(*entries));
    if(!entries)b_fail("out of memory");
    BD fresh={capacity,d->count,entries};
    for(uint32_t i=0;i<d->cap;i++)if(d->entries[i].hash)
        *b_find(&fresh,d->entries[i].key,d->entries[i].hash)=d->entries[i];
    BSlot *retired=o->owned;
    if(retired && retired!=d->entries)b_fail("invalid private map owner");
#ifdef LF_ARENA_STATS
    uint64_t before=retired?(uint64_t)d->cap*sizeof(BSlot):0;
    uint64_t now=(uint64_t)capacity*sizeof(BSlot);
    o->bytes_allocated+=now; o->bytes_released+=before;
    if(before+now>o->peak_bytes)o->peak_bytes=before+now;
#endif
    *d=fresh; o->owned=entries;
    /* Never free a small arena-backed array, nor any copied key/value. */
    free(retired); return 1;
}
static inline void b_private_map_drain(void) {
    for(size_t j=0;j<256;j++){
        LFPrivateMap *o=atomic_exchange_explicit(&lf_pm_heads[j],NULL,memory_order_acq_rel);
        while(o){free(o->owned);o=o->next;}
    }
}
BV *lf_map(void) { return box(b_map()); }
void lf_put(BV *v, BV *k, BV *x) { b_put(*v, *k, *x); }
BV *lf_at(BV *v, BV *k) { return box(b_at(*v, *k)); }
/* Non-retaining lookup. out is a caller-owned BV slot, never an internal
   hash-table slot. Snapshot before writing, including if out aliases an input.
   It owns no heap data: the copied descriptor follows the ordinary BV rules. */
void lf_map_read_into(const BV *map, const BV *key, BV *out) {
    BV value = b_at(*map, *key);
    *out = value;
}
int32_t lf_map_contains_word(BV *x, BV *k) { return b_map_contains(*x, *k).i; }
int32_t lf_map_contains_i32_word(BV *x, int32_t k) { return b_map_contains(*x, bi(k)).i; }
BV *lf_map_contains(BV *x, BV *k) { return box(bb(lf_map_contains_word(x,k))); }
BV *lf_map_get(BV *v, BV *key) { return box(b_map_get(*v, *key)); }
BV *lf_index_ref(BV *v, BV *key, int32_t mode) { return box(b_index_ref(*v, *key, mode)); }
BV *lf_load(BV *v) { return box(b_load(*v)); }
void lf_store(BV *v, BV *x) { b_store(*v, *x); }

BV *lf_unwrap(BV *x) { return box(b_must(*x)); }
BV *lf_try_unwrap(BV *v) { return box(b_unwrap(*v)); }
#ifdef LF_STDLIB_MESSAGES
extern BV *lfcore_result_message(int32_t kind, uint64_t word, const BV *detail);
static BV runtime_result(BV v) {
    if (v.kind == B_OK) return v.items[0];
    BV payload = v.items[0];
    uint64_t word = 0;
    if (payload.kind == B_UINT64) word = payload.u64;
    else if (payload.kind == B_BOOL || payload.kind == B_INT || payload.kind == B_UINT)
        word = (uint32_t)payload.i;
    BV detail = payload.kind == B_TEXT ? payload : bt("");
    b_error = lfcore_result_message(payload.kind, word, &detail)->s;
    return bi(0);
}
BV *lf_unwrap_result(BV *v) {
    BV result = runtime_result(*v);
    if (b_error) b_fail(b_error);
    return box(result);
}
BV *lf_try_unwrap_result(BV *v) { return box(runtime_result(*v)); }
#else
BV *lf_unwrap_result(BV *v) { return box(b_must_result(*v)); }
BV *lf_try_unwrap_result(BV *v) { return box(b_unwrap_result(*v)); }
#endif
int32_t lf_pending(void) { return b_error != NULL; }
void lf_restore_error(BV *msg) { b_error = msg->s; }
BV *lf_catch(void) {
    const char *msg = b_error;
    b_error = NULL;
    return box(bt(msg));
}

// Lifted functions use a pointer-only ABI, including across worker threads.
typedef BV *(*LFBody)(BV *, BV *);
typedef struct { LFBody body; BV captures; } LFClosure;
static BV lf_dispatch(BV f, BV args) {
    LFClosure *code = f.items[1].ptr;
    BV *result = code->body(&code->captures, &args);
    return result ? *result : bi(0);
}
BV *lf_closure(LFBody body, BV *captures) {
    BV f = b_closure(lf_dispatch, 1);
    LFClosure *code = b_alloc(1, sizeof *code);
    code->body = body;
    code->captures = captures ? *captures : bi(0);
    f.items[1].ptr = code;
    return box(f);
}
BV *lf_invoke(BV *f, BV *args) { return box(b_invoke(*f, *args)); }
static BV lf_task(BV env, BV unused) {
    (void)unused;
    return b_invoke(env.items[1], env.items[2]);
}
BV *lf_launch(BV *fn, BV *args) {
    BV task = b_closure(lf_task, 2);
    task.items[1] = *fn;
    task.items[2] = args ? *args : bi(0);
    return box(b_launch(task));
}
BV *lf_await(BV *f) { return box(b_await(*f)); }
static BV lf_stage_task(BV env, BV unused) {
    (void)unused;
    BV args = env.items[2];
    BV result = b_invoke(env.items[1], args);
    // A failed consumer cannot drain its inputs. Wake its producers and
    // propagate the same cause, even when the producer is joined first.
    if (b_error) {
        for (int i = 0; i < env.items[3].i; i++) b_close_with_error(args.items[i], b_error);
    }
    for (int i = env.items[3].i; i < env.items[4].i; i++) b_close(args.items[i]);
    return result;
}
BV *lf_stage(BV *fn, BV *args, int32_t start, int32_t end) {
    BV task = b_closure(lf_stage_task, 4);
    task.items[1] = *fn;
    task.items[2] = *args;
    task.items[3] = bi(start);
    task.items[4] = bi(end);
    return box(b_launch(task));
}
static int32_t lf_partition(int32_t lo, int32_t hi, int i, int workers) {
#ifdef LF_STDLIB
    return lfcore_partition(lo,hi,i,workers);
#else
    return (int32_t)(lo + ((int64_t)hi-lo)*i/workers);
#endif
}
#ifdef LF_PARALLEL_POOL
#include "parallel_pool.h"
#endif
void lf_parallel(BV *fn, int32_t lo, int32_t hi, int32_t workers) {
    if (workers < 1 || workers > 32) b_fail("invalid parallel worker count");
    int64_t length = (int64_t)hi - lo;
    if (length <= 0) return;
    if (length < workers) workers = (int32_t)length;
#ifdef LF_PARALLEL_POOL
    if (lf_pool_run(*fn,lo,hi,workers)) return;
#endif
    BV *jobs[32];
    for (int i = 0; i < workers; i++) {
        BV args = b_group(B_ARRAY, 2);
        args.items[0] = bi(lf_partition(lo,hi,i,workers));
        args.items[1] = bi(lf_partition(lo,hi,i+1,workers));
        jobs[i] = lf_launch(fn, &args);
    }
    for (int i = 0; i < workers; i++) (void)b_await(*jobs[i]);
}

BV *lf_channel(BV *n) { return box(b_channel(*n)); }
/* This representation is selected only for a compiler-proven private edge:
   one ordinary Int32 writer, one ordinary Int32 reader, positive capacity.
   A stage worker or the pipeline failure handler may still close either end.
   No select/recv_cancel, handle alias or independently scheduled capture. */
#define LF_SPSC_CLOSED (UINT32_C(1)<<31)
#define LF_SPSC_MASK (LF_SPSC_CLOSED-1u)
typedef struct {
    BChannel q; /* same close/arena lifetime as every channel */
    int32_t *slots;
    _Atomic uint32_t head;
    _Atomic int reader_waiting;
    int read_slot;
    unsigned char separate[64]; /* keep independent endpoint cursors apart */
    _Atomic uint32_t tail; /* owner publishes; any closer may add CLOSED */
    _Atomic int writer_waiting;
    int write_slot;
} LFSpsc;

/* A compare-and-park event: if a notification occurred before entering
   the kernel the expected value differs and the call does not sleep.
   Resolve the Windows synchronization API once, keeping the baseline's
   existing import requirements. Unsupported hosts keep generic channels. */
#ifdef _WIN32
static INIT_ONCE lf_addr_once=INIT_ONCE_STATIC_INIT;
static BOOL (WINAPI *lf_addr_wait)(volatile VOID*,PVOID,SIZE_T,DWORD);
static VOID (WINAPI *lf_addr_wake)(PVOID);
static BOOL CALLBACK lf_addr_init(PINIT_ONCE once,PVOID param,PVOID *ctx){
    (void)once;(void)param;(void)ctx;
    HMODULE k=GetModuleHandleW(L"kernelbase.dll");
    if(k){
        lf_addr_wait=(BOOL (WINAPI *)(volatile VOID*,PVOID,SIZE_T,DWORD))GetProcAddress(k,"WaitOnAddress");
        lf_addr_wake=(VOID (WINAPI *)(PVOID))GetProcAddress(k,"WakeByAddressSingle");
    }
    return TRUE;
}
#endif
static int lf_spsc_supported(void){
    if(sizeof(_Atomic int)!=4)return 0;
#ifdef _WIN32
    InitOnceExecuteOnce(&lf_addr_once,lf_addr_init,NULL,NULL);
    return lf_addr_wait&&lf_addr_wake;
#elif defined(__linux__) && defined(SYS_futex)
    /* Mismatching value makes this a nonblocking availability check; some
       sandboxes disallow the private futex operation despite a Linux ABI. */
    int unused=0;
    return syscall(SYS_futex,&unused,FUTEX_WAIT_PRIVATE,1,NULL,NULL,0)==-1 && errno==EAGAIN;
#else
    return 0;
#endif
}
static void lf_wait_event(_Atomic int *event){
#ifdef _WIN32
    int armed=1;
    if(!lf_addr_wait((volatile VOID*)event,&armed,sizeof(armed),INFINITE))
        b_fail("private channel wait failed");
#elif defined(__linux__) && defined(SYS_futex)
    long rc=syscall(SYS_futex,event,FUTEX_WAIT_PRIVATE,1,NULL,NULL,0);
    if(rc<0 && errno!=EINTR && errno!=EAGAIN)b_fail("private channel wait failed");
#else
    (void)event;b_fail("private channel wait unavailable");
#endif
}
static void lf_signal_event(_Atomic int *event){
    if(!atomic_load(event) || !atomic_exchange(event,0))return;
#ifdef _WIN32
    lf_addr_wake((PVOID)event);
#elif defined(__linux__) && defined(SYS_futex)
    if(syscall(SYS_futex,event,FUTEX_WAKE_PRIVATE,1,NULL,NULL,0)<0)
        b_fail("private channel wake failed");
#endif
}
static uint32_t lf_spsc_distance(uint32_t tail,uint32_t head){
    return (tail-head)&LF_SPSC_MASK;
}
/* Called with the queue lock, after recording the original stage error.
   CAS on the same word orders a send commit against error/ordinary close.
   Unread buffered values retain their normal drain-before-closed behavior. */
static void lf_spsc_close(BChannel *q){
    LFSpsc *s=(LFSpsc*)q;
    atomic_fetch_or(&s->tail,LF_SPSC_CLOSED);
    lf_signal_event(&s->reader_waiting);lf_signal_event(&s->writer_waiting);
}
BV *lf_channel_spsc_i32(BV *n){
    if(n->i<=0 || !lf_spsc_supported())return lf_channel(n);
    LFSpsc *s=b_alloc(1,sizeof(*s));
    atomic_init(&s->head,0);atomic_init(&s->tail,0);
    atomic_init(&s->reader_waiting,0);atomic_init(&s->writer_waiting,0);
    if(!atomic_is_lock_free(&s->head) || !atomic_is_lock_free(&s->tail) || !atomic_is_lock_free(&s->reader_waiting))
        return lf_channel(n);
    BChannel *q=&s->q;
    q->cap=n->i;q->private_close=lf_spsc_close;
    s->slots=b_alloc((size_t)q->cap,sizeof(*s->slots));
    if(b_mutex_init(&q->mu))b_fail("channel mutex initialization failed");
    b_lock();q->next=b_channels;b_channels=q;b_unlock();
    return box((BV){B_CHANNEL,0,.ptr=q});
}
/* Register before the SC state recheck. The notifier either sees our
   registration or its publication precedes our recheck. Clearing the
   event before OS wake closes the check-to-park window. Only the sole
   reader (writer) can park on its respective event. */
static void lf_spsc_park(LFSpsc *s,int send){
    _Atomic int *event=send?&s->writer_waiting:&s->reader_waiting;
    atomic_store(event,1);
    uint32_t t=atomic_load(&s->tail), h=atomic_load(&s->head);
    uint32_t count=lf_spsc_distance(t,h);
    if(!(t&LF_SPSC_CLOSED) && (send?count==(uint32_t)s->q.cap:count==0))
        lf_wait_event(event);
    atomic_store(event,0);
}
static void lf_spsc_put(LFSpsc *s,int32_t x){
    BChannel *q=&s->q;
    for(;;){
        uint32_t t=atomic_load(&s->tail),h=atomic_load(&s->head);
        if(t&LF_SPSC_CLOSED){
            b_native_lock(&q->mu);
            (void)b_send_closed(q); /* copies cause to this worker, unlocks */
            return;
        }
        if(lf_spsc_distance(t,h)==(uint32_t)q->cap){lf_spsc_park(s,1);continue;}
        int slot=s->write_slot;
        s->slots[slot]=x;
        uint32_t next=(t+1u)&LF_SPSC_MASK;
        /* No other sender can own this slot. If close wins, the unwitnessed
           write is never published; no consumer can access that free slot. */
        if(!atomic_compare_exchange_strong(&s->tail,&t,next))continue;
        s->write_slot=(slot+1==q->cap)?0:slot+1;
        lf_signal_event(&s->reader_waiting);return;
    }
}
static int32_t lf_spsc_take(LFSpsc *s){
    for(;;){
        uint32_t t=atomic_load(&s->tail),h=atomic_load(&s->head);
        if(lf_spsc_distance(t,h)){
            int slot=s->read_slot;int32_t x=s->slots[slot];
            s->read_slot=(slot+1==s->q.cap)?0:slot+1;
            atomic_store(&s->head,(h+1u)&LF_SPSC_MASK);
            lf_signal_event(&s->writer_waiting);return x;
        }
        if(t&LF_SPSC_CLOSED)return 0;
        lf_spsc_park(s,0);
    }
}


BV *lf_send(BV *q, BV *x) { b_send(*q, *x); return NULL; }
BV *lf_try_send(BV *q, BV *x) { b_try_send(*q, *x); return NULL; }
BV *lf_recv(BV *q) { return box(b_recv(*q)); }
BV *lf_recv_i32(BV *q) { return box(b_recv_i32(*q)); }
/* An arbitrary typed channel is still general purpose. Only the compiler
   constructor for a proven private edge enables single-owner operations. */
void lf_try_send_i32_word(BV *q, int32_t x) {
    BChannel *ch=q->ptr;
    if(ch->private_close)lf_spsc_put((LFSpsc*)ch,x);else b_try_send(*q,bi(x));
}
void lf_send_i32_word(BV *q, int32_t x) {
    lf_try_send_i32_word(q,x);if(b_error)b_fail(b_error);
}
int32_t lf_recv_i32_word(BV *q) {
    BChannel *ch=q->ptr;
    return ch->private_close?lf_spsc_take((LFSpsc*)ch):b_recv_i32(*q).i;
}
BV *lf_close(BV *q) { b_close(*q); return NULL; }
BV *lf_select(BV *arg) { return box(b_select(*arg)); }
BV *lf_select_case(BV *chs, int32_t blocking) {
    BV val = bi(0);
    int idx = b_select_case(chs->items, chs->len, blocking, &val);
    BV res = b_group(B_ARRAY, 2);
    res.items[0] = bi(idx);
    res.items[1] = val;
    return box(res);
}
BV *lf_cancel_token(void) { return box(b_cancel_token()); }
BV *lf_cancel(BV *tok) { b_cancel(*tok); return NULL; }
BV *lf_is_cancelled(BV *tok) { return box(b_is_cancelled(*tok)); }
BV *lf_recv_cancel(BV *q, BV *tok) { return box(b_recv_cancel(*q, *tok)); }

#ifdef LF_ATOMIC_I32
#include <stdatomic.h>
#if defined(__linux__)
#include <linux/futex.h>
#include <sys/syscall.h>
#include <errno.h>
/* Strict C11 feature profiles need not expose the GNU syscall prototype. */
extern long syscall(long, ...);
#endif
/* A private, immutable tag distinguishes the cell from generic Atomic<T>.
   Using unsigned storage preserves Int32 wrapping and fetch-add returns old. */
enum { LF_WORD_CELL = B_UINT64 + 1 };
typedef _Atomic(uint32_t) LFWord;
#endif
BV *lf_atomic(BV *v) {
#ifdef LF_ATOMIC_I32
    if (v->kind == B_INT) {
        LFWord *p = b_alloc(1,sizeof *p);
        atomic_init(p,(uint32_t)v->i);
        return box((BV){LF_WORD_CELL,0,.ptr=p});
    }
#endif
    return box(b_atomic(*v));
}
BV *lf_atomic_load(BV *v) {
#ifdef LF_ATOMIC_I32
    if (v->kind == LF_WORD_CELL) return box(bi((int32_t)atomic_load((LFWord *)v->ptr)));
#endif
    return box(b_atomic_load(*v));
}
BV *lf_atomic_store(BV *v, BV *x) {
#ifdef LF_ATOMIC_I32
    if (v->kind == LF_WORD_CELL) {
        atomic_store((LFWord *)v->ptr,(uint32_t)x->i);
        return NULL;
    }
#endif
    b_atomic_store(*v, *x);
    return NULL;
}
BV *lf_atomic_add(BV *v, BV *delta) {
#ifdef LF_ATOMIC_I32
    if (v->kind == LF_WORD_CELL) {
        uint32_t old = atomic_fetch_add((LFWord *)v->ptr,(uint32_t)delta->i);
        return box(bi((int32_t)old));
    }
#endif
    return box(b_atomic_add(*v, *delta));
}
BV *lf_mutex(BV *v) { return box(b_mutex(*v)); }
BV *lf_lock(BV *v) { b_mutex_lock(*v); return NULL; }
BV *lf_unlock(BV *v) { b_mutex_unlock(*v); return NULL; }
BV *lf_mutex_get(BV *v) { return box(b_mutex_get(*v)); }
BV *lf_mutex_set(BV *v, BV *x) { b_mutex_set(*v, *x); return NULL; }

BV *lf_read_file(BV *cap, BV *path) { return box(b_read_file(*cap, *path)); }
BV *lf_write_file(BV *cap, BV *path, BV *value) { return box(b_write_file(*cap, *path, *value)); }
BV *lf_now_ms(void) { return box(b_now_ms()); }
BV *lf_sleep_ms(BV *ms) { b_sleep_ms(*ms); return NULL; }
BV *lf_env_get(BV *name) { return box(b_env_get(*name)); }
BV *lf_tcp_listen(BV *host, BV *port) { return box(b_tcp_listen(*host, *port)); }
BV *lf_tcp_listener_port(BV *fd) { return box(b_tcp_listener_port(*fd)); }
BV *lf_tcp_accept(BV *fd) { return box(b_tcp_accept(*fd)); }
BV *lf_tcp_connect(BV *host, BV *port) { return box(b_tcp_connect(*host, *port)); }
BV *lf_tcp_read(BV *fd, BV *maxb) { return box(b_tcp_read(*fd, *maxb)); }
BV *lf_tcp_write(BV *fd, BV *text) { return box(b_tcp_write(*fd, *text)); }
BV *lf_tcp_read_bytes(BV *fd, BV *maxb) { return box(b_tcp_read_bytes(*fd, *maxb)); }
BV *lf_tcp_write_bytes(BV *fd, BV *data) { return box(b_tcp_write_bytes(*fd, *data)); }
BV *lf_tcp_close(BV *fd) { b_tcp_close(*fd); return NULL; }
