/* Minimal C runtime for the direct LLVM backend.
   Value boxing, unboxing, record/array/option/result construction, field/byte
   access, text/bytes/array/map length, and basic reference projections are
   emitted directly as LLVM IR using the 16-byte BV layout verified below.
   The direct build links the LanFlow standard library into this object.
   The standalone C path remains available for bootstrap comparisons. */
#include "lf_boot.h"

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

BV *lf_map(void) { return box(b_map()); }
void lf_put(BV *v, BV *k, BV *x) { b_put(*v, *k, *x); }
BV *lf_at(BV *v, BV *k) { return box(b_at(*v, *k)); }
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
BV *lf_send(BV *q, BV *x) { b_send(*q, *x); return NULL; }
BV *lf_try_send(BV *q, BV *x) { b_try_send(*q, *x); return NULL; }
BV *lf_recv(BV *q) { return box(b_recv(*q)); }
BV *lf_recv_i32(BV *q) { return box(b_recv_i32(*q)); }
/* Scalar transport changes only the call ABI. The shared queue still owns
   a by-value BV copy, including during a rendezvous or a select. */
void lf_send_i32_word(BV *q, int32_t x) { b_send(*q, bi(x)); }
void lf_try_send_i32_word(BV *q, int32_t x) { b_try_send(*q, bi(x)); }
int32_t lf_recv_i32_word(BV *q) { return b_recv_i32(*q).i; }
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
