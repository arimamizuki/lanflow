"""Small C11 ABI for native LLVM Map and concurrency lowering."""

from .native_stdlib import UTF8_RUNTIME

LLVM_RUNTIME_C = r'''
#define _POSIX_C_SOURCE 200809L
#if defined(_WIN32) && !defined(_WIN32_WINNT)
#define _WIN32_WINNT 0x0600
#endif
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <time.h>
#include <errno.h>
''' + UTF8_RUNTIME + r'''
// A Bytes view need not end at a NUL. Return NULL on success.
const char *lf_llvm_text_from_utf8(const unsigned char *p, int32_t n, const char **out) {
    *out = NULL;
    if (n < 0 || !lf_text_utf8_valid(p, (size_t)n)) return "invalid UTF-8 text";
    if (!n) { *out = ""; return NULL; }
    char *text = (char *)malloc((size_t)n + 1);
    if (!text) return "text_from_utf8 allocation failed";
    memcpy(text, p, (size_t)n);
    text[n] = '\0';
    *out = text;
    return NULL;
}

#ifdef __wasi__
// WASI Preview 1 has no native worker threads. A blocking operation
// may run an already queued job to completion, never busy-wait.
typedef struct { unsigned owner, depth; } LFMu;
typedef int LFCv;
static unsigned lf_job_depth;
static void lf_run_one(void);
static void lf_mu_init(LFMu *m) { m->owner = m->depth = 0; }
static void lf_mu_lock(LFMu *m) {
    // A nested job cannot resume the suspended owner. Fail explicitly
    // rather than letting another job enter its critical section.
    if (m->depth && m->owner != lf_job_depth) {
        fputs("WASI mutex held by suspended job\n", stderr); abort();
    }
    m->owner = lf_job_depth; ++m->depth;
}
static void lf_mu_unlock(LFMu *m) {
    if (!m->depth || m->owner != lf_job_depth) abort();
    --m->depth;
}
static void lf_cv_init(LFCv *c) { *c = 0; }
static void lf_cv_wait(LFCv *c, LFMu *m) {
    (void)c; lf_mu_unlock(m); lf_run_one(); lf_mu_lock(m);
}
static void lf_cv_wake(LFCv *c) { (void)c; }
static void lf_wait_destroy(LFMu *m, LFCv *c) { (void)m; (void)c; }
#elif defined(_WIN32)
#include <windows.h>
typedef CRITICAL_SECTION LFMu;
typedef CONDITION_VARIABLE LFCv;
static void lf_mu_init(LFMu *m) { InitializeCriticalSection(m); }
static void lf_mu_lock(LFMu *m) { EnterCriticalSection(m); }
static void lf_mu_unlock(LFMu *m) { LeaveCriticalSection(m); }
static void lf_cv_init(LFCv *c) { InitializeConditionVariable(c); }
static void lf_cv_wait(LFCv *c, LFMu *m) { SleepConditionVariableCS(c, m, INFINITE); }
static void lf_cv_wake(LFCv *c) { WakeAllConditionVariable(c); }
static void lf_wait_destroy(LFMu *m, LFCv *c) { (void)c; DeleteCriticalSection(m); }
#else
#include <pthread.h>
typedef pthread_mutex_t LFMu;
typedef pthread_cond_t LFCv;
static void lf_mu_init(LFMu *m) {
    pthread_mutexattr_t a;
    pthread_mutexattr_init(&a);
    pthread_mutexattr_settype(&a, PTHREAD_MUTEX_RECURSIVE);
    pthread_mutex_init(m, &a);
    pthread_mutexattr_destroy(&a);
}
static void lf_mu_lock(LFMu *m) { pthread_mutex_lock(m); }
static void lf_mu_unlock(LFMu *m) { pthread_mutex_unlock(m); }
static void lf_cv_init(LFCv *c) { pthread_cond_init(c, NULL); }
static void lf_cv_wait(LFCv *c, LFMu *m) { pthread_cond_wait(c, m); }
static void lf_cv_wake(LFCv *c) { pthread_cond_broadcast(c); }
static void lf_wait_destroy(LFMu *m, LFCv *c) { pthread_cond_destroy(c); pthread_mutex_destroy(m); }
#endif
static void *lf_alloc(size_t n) { void *p = calloc(1, n ? n : 1); if (!p) abort(); return p; }
// Read-only homogeneous records have consecutive i32 fields. Keep the
// caller's array untouched and own just one allocation for all hot columns.
void *lf_llvm_soa_pack_i32(const void *src, int32_t length, int32_t stride, uint32_t mask) {
    if (length < 0 || stride < 1 || stride > 32 || !mask) abort();
    size_t fields[32], used = 0, n = (size_t)length;
    for (int i = 0; i < stride; ++i)
        if (mask & (UINT32_C(1) << i)) fields[used++] = (size_t)i;
    if (!used || n > SIZE_MAX / sizeof(int32_t) / (size_t)stride) abort();
    int32_t *out = lf_alloc(n * used * sizeof(int32_t));
    for (size_t row = 0; row < n; ++row) {
        const unsigned char *p = (const unsigned char *)src + row * stride * sizeof(int32_t);
        for (size_t col = 0; col < used; ++col)
            memcpy(out + col * n + row, p + fields[col] * sizeof(int32_t), sizeof(int32_t));
    }
    return out;
}
void lf_llvm_soa_free(void *ptr) { free(ptr); }
int32_t lf_llvm_text_len(const char *s) { return (int32_t)strlen(s ? s : ""); }
int32_t lf_llvm_text_byte_at(const char *s, int32_t index) {
    return s && index >= 0 && (size_t)index < strlen(s) ? (unsigned char)s[index] : -1;
}
int32_t lf_llvm_text_cmp(const char *a, const char *b) {
    return strcmp(a ? a : "", b ? b : "");
}
int32_t lf_llvm_text_join_len(const char *a, const char *b) {
    return (int32_t)(strlen(a ? a : "") + strlen(b ? b : ""));
}
int32_t lf_llvm_text_join_eq(const char *a, const char *b, const char *other) {
    if (!a) a = "";
    if (!b) b = "";
    if (!other) other = "";
    size_t n = strlen(a);
    // strncmp stops on a shorter other. Only advance after a full prefix match.
    return strncmp(a, other, n) == 0 && strcmp(b, other + n) == 0;
}
char *lf_llvm_text_concat(const char *a, const char *b) {
    if (!a) a = "";
    if (!b) b = "";
    size_t n = strlen(a), m = strlen(b);
    if (n >= SIZE_MAX - m) abort();
    char *out = lf_alloc(n + m + 1);
    memcpy(out, a, n);
    memcpy(out + n, b, m + 1);
    return out;
}


// Keep the Array ABI out of the C call boundary (different aggregate
// conventions on Win64 and SysV). Store the strings behind the pointer table.
char **lf_llvm_text_split(const char *s, const char *sep, int32_t *count) {
    size_t len = strlen(s), step = strlen(sep);
    size_t n = step ? 1 : len;
    if (step) {
        const char *p = s;
        while ((p = strstr(p, sep)) != NULL) { ++n; p += step; }
    }
    if (n > INT32_MAX || n > (SIZE_MAX - len) / (sizeof(char *) + 1)) abort();
    *count = (int32_t)n;
    char **table = lf_alloc(n * (sizeof(char *) + 1) + len);
    char *dest = (char *)(table + n);
    for (size_t i = 0; i < n; ++i) {
        const char *end = step ? strstr(s, sep) : s + 1;
        size_t bytes = end ? (size_t)(end - s) : strlen(s);
        table[i] = dest;
        memcpy(dest, s, bytes);
        dest[bytes] = '\0';
        dest += bytes + 1;
        if (end) s = end + step;
    }
    return table;
}
char *lf_llvm_text_join(int32_t count, const char *const *parts, const char *sep) {
    size_t total = 1, step = strlen(sep);
    for (int32_t i = 0; i < count; ++i) {
        size_t n = strlen(parts[i]);
        if (n > SIZE_MAX - total) abort();
        total += n;
        if (i && step > SIZE_MAX - total) abort();
        if (i) total += step;
    }
    char *out = lf_alloc(total), *p = out;
    for (int32_t i = 0; i < count; ++i) {
        if (i) { memcpy(p, sep, step); p += step; }
        size_t n = strlen(parts[i]);
        memcpy(p, parts[i], n);
        p += n;
    }
    *p = '\0';
    return out;
}

// Index plus one leaves zero as the empty-slot sentinel. Dense payloads
// stay in insertion order, independent of the probing layout.
typedef struct {
    uint64_t hash;
    union { char *text; unsigned char number[8]; };
    uint32_t slot;
    unsigned char *borrowed;
} LFMapEntry;
typedef struct { int32_t key_bytes, width, size, cap; LFMapEntry *entries; unsigned char *values; } LFMap;
static void lf_map_storage(LFMap *m, int32_t cap) {
    size_t stride = sizeof(LFMapEntry) + (size_t)m->width;
    if ((size_t)cap > SIZE_MAX / stride) abort();
    m->cap = cap;
    m->entries = (LFMapEntry *)lf_alloc((size_t)cap * stride);
    m->values = (unsigned char *)(m->entries + cap);
}
static unsigned char *lf_map_value(LFMap *m, LFMapEntry *e) {
    if (e->borrowed) return e->borrowed;
    return m->values + (size_t)(e->slot - 1) * (size_t)m->width;
}
static uint64_t lf_hash(const void *key, int key_bytes) {
    uint64_t h = UINT64_C(1469598103934665603);
    if (!key_bytes) {
        const unsigned char *s = (const unsigned char *)*(const char *const *)key;
        while (*s) { h = (h ^ *s++) * UINT64_C(1099511628211); }
    } else {
        const unsigned char *s = (const unsigned char *)key;
        for (int i = 0; i < key_bytes; ++i) h = (h ^ s[i]) * UINT64_C(1099511628211);
    }
    return h;
}
static LFMapEntry *lf_map_find(LFMap *m, const void *key, uint64_t h) {
    size_t i = (size_t)(h & (uint64_t)(m->cap - 1));
    for (;;) {
        LFMapEntry *e = &m->entries[i];
        if (!e->slot || (e->hash == h && (!m->key_bytes
            ? strcmp(e->text, *(const char *const *)key) == 0
            : memcmp(e->number, key, (size_t)m->key_bytes) == 0))) return e;
        i = (i + 1) & (size_t)(m->cap - 1);
    }
}
static void lf_map_grow(LFMap *m) {
    LFMapEntry *old = m->entries;
    int32_t oldcap = m->cap;
    unsigned char *values = m->values;
    if (oldcap > INT32_MAX / 2) abort();
    lf_map_storage(m, oldcap * 2);
    memcpy(m->values, values, (size_t)m->size * (size_t)m->width);
    for (int32_t i = 0; i < oldcap; ++i) if (old[i].slot) {
        LFMapEntry *e = lf_map_find(m, !m->key_bytes ? (const void *)&old[i].text : (const void *)old[i].number, old[i].hash);
        *e = old[i];
    }
    free(old);
}
// Keep the original tags 0 (Int32) and 1 (Text). Negative tags specify
// numeric key widths in bytes, including sub-word and 64-bit keys.
void *lf_llvm_map_new(int32_t key_kind, int32_t val_bytes) {
    if (key_kind < -8 || key_kind > 1) abort();
    LFMap *m = (LFMap *)lf_alloc(sizeof(*m));
    m->key_bytes = key_kind == 1 ? 0 : (key_kind == 0 ? 4 : -key_kind);
    m->width = val_bytes > 0 ? val_bytes : 1; lf_map_storage(m, 16);
    return m;
}
void lf_llvm_map_set(void *map, const void *key, const void *value) {
    LFMap *m = (LFMap *)map;
    uint64_t h = lf_hash(key, m->key_bytes);
    LFMapEntry *e = lf_map_find(m, key, h);
    if (!e->slot) {
        if ((m->size + 1LL) * 10 >= (int64_t)m->cap * 7) {
            lf_map_grow(m);
            e = lf_map_find(m, key, h);
        }
        e->slot = (uint32_t)++m->size; e->hash = h;
        if (!m->key_bytes) {
            const char *s = *(const char *const *)key;
            e->text = (char *)lf_alloc(strlen(s) + 1);
            strcpy(e->text, s);
        } else memcpy(e->number, key, (size_t)m->key_bytes);
    }
    memcpy(lf_map_value(m, e), value, (size_t)m->width);
}
bool lf_llvm_map_get(void *map, const void *key, void *out) {
    LFMap *m = (LFMap *)map;
    LFMapEntry *e = lf_map_find(m, key, lf_hash(key, m->key_bytes));
    if (e->slot) memcpy(out, lf_map_value(m, e), (size_t)m->width);
    else memset(out, 0, (size_t)m->width);
    return e->slot != 0;
}
// Promote only borrowed payloads. The entry (including the pointer) moves
// on rehash, but all reads, writes and aliases keep using the same cell.
void *lf_llvm_map_borrow(void *map, const void *key) {
    LFMap *m = (LFMap *)map;
    LFMapEntry *e = lf_map_find(m, key, lf_hash(key, m->key_bytes));
    if (!e->slot) abort();
    if (!e->borrowed) {
        unsigned char *cell = lf_alloc((size_t)m->width);
        memcpy(cell, lf_map_value(m, e), (size_t)m->width);
        e->borrowed = cell;
    }
    return e->borrowed;
}
void lf_llvm_map_free(void *map) {
    LFMap *m = (LFMap *)map;
    // Text keys are copied on insertion. Values are shallow byte copies.
    for (int32_t i = 0; i < m->cap; ++i) {
        if (!m->key_bytes && m->entries[i].slot) free(m->entries[i].text);
        free(m->entries[i].borrowed);
    }
    free(m->entries);
    free(m);
}
int32_t lf_llvm_map_len(void *map) { return ((LFMap *)map)->size; }

// Only waits made from native worker callbacks consume pool capacity.
#ifdef __wasi__
#define lf_job_wait lf_cv_wait
#define lf_job_lock lf_mu_lock
#else
// Snapshot the wait policy at dequeue while holding the queue mutex.
// Only this thread reads or changes its flag while running a callback.
static _Thread_local bool lf_track_waits;
static bool lf_rt_auto;
static int lf_rt_target = 256;
static void lf_blocked(int delta);
static void lf_job_wait(LFCv *cv, LFMu *mu) {
    if (lf_track_waits) lf_blocked(1);
    lf_cv_wait(cv, mu);
    if (lf_track_waits) lf_blocked(-1);
}
static void lf_job_lock(LFMu *mu) {
    if (!lf_track_waits) { lf_mu_lock(mu); return; }
#ifdef _WIN32
    if (TryEnterCriticalSection(mu)) return;
#else
    if (pthread_mutex_trylock(mu) == 0) return;
#endif
    lf_blocked(1);
    lf_mu_lock(mu);
    if (lf_track_waits) lf_blocked(-1);
}
#endif
typedef struct { LFMu mu; LFCv cv; bool notified; } LFSelect;
typedef struct LFLink { LFSelect *waiter; struct LFLink *next, **prev; } LFLink;
typedef struct {
    LFMu mu; LFCv cv; size_t width, cap, head, size;
    bool closed, rendezvous; uint64_t receipts;
    unsigned char *data; LFLink *subscribers;
} LFChan;
void *lf_llvm_chan_new(int32_t cap, int32_t elem_bytes) {
    if (cap < 0) abort();
    LFChan *c = (LFChan *)lf_alloc(sizeof(*c));
    lf_mu_init(&c->mu); lf_cv_init(&c->cv);
    c->rendezvous = cap == 0;
    c->cap = cap > 0 ? (size_t)cap : 1; c->width = elem_bytes > 0 ? (size_t)elem_bytes : 1;
    if (c->cap > SIZE_MAX / c->width) abort();
    c->data = (unsigned char *)lf_alloc(c->cap * c->width);
    return c;
}
void lf_llvm_chan_send(void *ch, const void *value) {
    LFChan *c = (LFChan *)ch;
    lf_mu_lock(&c->mu);
    while (c->size == c->cap && !c->closed) lf_job_wait(&c->cv, &c->mu);
    if (c->closed) { lf_mu_unlock(&c->mu); fputs("send on closed channel\n", stderr); abort(); }
    uint64_t before = c->receipts;
    memcpy(c->data + ((c->head + c->size) % c->cap) * c->width, value, c->width);
    // Only the empty -> nonempty transition can unblock receivers.
    // Broadcast wakes all current waiters. Select registrations are separate.
    if (++c->size == 1) lf_cv_wake(&c->cv);
    // Channel -> waiter is the only nested lock order. The channel
    // lock protects the lifetime of every linked stack waiter.
    for (LFLink *link = c->subscribers; link; link = link->next) {
        LFSelect *w = link->waiter;
        lf_mu_lock(&w->mu);
        if (!w->notified) { w->notified = true; lf_cv_wake(&w->cv); }
        lf_mu_unlock(&w->mu);
    }
    if (c->rendezvous) {
        while (!c->closed && c->receipts == before) lf_job_wait(&c->cv, &c->mu);
        if (c->receipts == before) { lf_mu_unlock(&c->mu); abort(); }
    }
    lf_mu_unlock(&c->mu);
}
static void lf_take_locked(LFChan *c, void *out) {
    if (c->rendezvous) ++c->receipts;
    if (out) memcpy(out, c->data + c->head * c->width, c->width);
    c->head = (c->head + 1) % c->cap;
    // Only the first dequeue from a full ring can unblock senders.
    if (c->size-- == c->cap) lf_cv_wake(&c->cv);
}
void lf_llvm_chan_recv(void *ch, void *out) {
    LFChan *c = (LFChan *)ch;
    lf_mu_lock(&c->mu);
    while (!c->size && !c->closed) lf_job_wait(&c->cv, &c->mu);
    if (c->size) {
        lf_take_locked(c, out);
    } else memset(out, 0, c->width);
    lf_mu_unlock(&c->mu);
}
void lf_llvm_chan_close(void *ch) {
    LFChan *c = (LFChan *)ch;
    lf_mu_lock(&c->mu);
    c->closed = true;
    if (c->rendezvous) c->size = 0;
    lf_cv_wake(&c->cv);
    lf_mu_unlock(&c->mu);
}
// A waiter is linked under the token lock and sleeps under the channel
// lock. Cancellation takes the locks in that order. Unlink only after
// releasing the channel, so a concurrent cancel cannot race stack reuse.
typedef struct LFCancelWait {
    LFChan *ch;
    bool stopped;
    struct LFCancelWait *next;
} LFCancelWait;
typedef struct { LFMu mu; bool cancelled; LFCancelWait *head; } LFCancel;
void *lf_llvm_cancel_token(void) {
    LFCancel *t = lf_alloc(sizeof *t);
    lf_mu_init(&t->mu);
    return t;
}
bool lf_llvm_is_cancelled(void *token) {
    LFCancel *t = token;
    lf_mu_lock(&t->mu);
    bool stopped = t->cancelled;
    lf_mu_unlock(&t->mu);
    return stopped;
}
void lf_llvm_cancel_token_free(void *token) {
    LFCancel *t = token;
#if defined(_WIN32)
    DeleteCriticalSection(&t->mu);
#elif !defined(__wasi__)
    pthread_mutex_destroy(&t->mu);
#endif
    free(t);
}
void lf_llvm_cancel(void *token) {
    LFCancel *t = token;
    lf_mu_lock(&t->mu);
    t->cancelled = true;
    for (LFCancelWait *w = t->head; w; w = w->next) {
        lf_mu_lock(&w->ch->mu);
        w->stopped = true;
        lf_cv_wake(&w->ch->cv);
        lf_mu_unlock(&w->ch->mu);
    }
    lf_mu_unlock(&t->mu);
}
bool lf_llvm_recv_cancel(void *ch, void *token, void *out) {
    LFChan *c = ch;
    LFCancel *t = token;
    lf_mu_lock(&t->mu);
    LFCancelWait waiter = {c, t->cancelled, t->head};
    t->head = &waiter;
    lf_mu_unlock(&t->mu);
    lf_mu_lock(&c->mu);
    while (!c->size && !c->closed && !waiter.stopped) lf_job_wait(&c->cv, &c->mu);
    bool got = c->size != 0;
    if (got) lf_take_locked(c, out);
    lf_mu_unlock(&c->mu);
    lf_mu_lock(&t->mu);
    LFCancelWait **p = &t->head;
    while (*p != &waiter) p = &(*p)->next;
    *p = waiter.next;
    lf_mu_unlock(&t->mu);
    return got;
}
// Probe and dequeue under the same lock, including unbound cases.
// Installing a subscription under that lock closes the scan-to-wait gap.
static int32_t lf_scan(LFChan **channels, int32_t n, void **outputs, void *shared,
                       LFSelect *waiter, LFLink *links) {
    static _Thread_local uint32_t cursor;
    uint32_t first = cursor % (uint32_t)n;
    for (int32_t k = 0; k < n; ++k) {
        int32_t i = (int32_t)((first + (uint32_t)k) % (uint32_t)n);
        LFChan *c = channels[i];
        lf_mu_lock(&c->mu);
        if (c->size) {
            lf_take_locked(c, outputs ? outputs[i] : shared);
            lf_mu_unlock(&c->mu);
            cursor = (uint32_t)i + 1;
            return i;
        }
        if (waiter) {
            LFLink *l = &links[i];
            l->waiter = waiter; l->prev = &c->subscribers; l->next = c->subscribers;
            if (l->next) l->next->prev = &l->next;
            c->subscribers = l;
        }
        lf_mu_unlock(&c->mu);
    }
    return -1;
}
int32_t lf_llvm_select_poll(void *array, int32_t n, void *out) {
    return n > 0 ? lf_scan(array, n, NULL, out, NULL, NULL) : -1;
}
int32_t lf_llvm_select_pick(void *array, int32_t n, int32_t has_default, void **outputs) {
    LFChan **channels = array;
    if (n <= 0) return -1;
    int32_t picked = lf_scan(channels, n, outputs, NULL, NULL, NULL);
    if (picked >= 0 || has_default) return picked;
    LFSelect waiter;
    lf_mu_init(&waiter.mu); lf_cv_init(&waiter.cv);
    LFLink local[8] = {0};
    if ((size_t)n > SIZE_MAX / sizeof(LFLink)) abort();
    LFLink *links = n <= 8 ? local : lf_alloc((size_t)n * sizeof(LFLink));
    do {
        waiter.notified = false;
        picked = lf_scan(channels, n, outputs, NULL, &waiter, links);
        if (picked < 0) {
            lf_mu_lock(&waiter.mu);
            while (!waiter.notified) lf_job_wait(&waiter.cv, &waiter.mu);
            lf_mu_unlock(&waiter.mu);
        }
        // Never hold the waiter mutex while acquiring a channel lock.
        for (int32_t i = 0; i < n; ++i) {
            LFLink *l = &links[i];
            if (!l->waiter) continue;
            LFChan *c = channels[i];
            lf_mu_lock(&c->mu);
            *l->prev = l->next;
            if (l->next) l->next->prev = l->prev;
            l->waiter = NULL;
            lf_mu_unlock(&c->mu);
        }
    } while (picked < 0);
    if (links != local) free(links);
    lf_wait_destroy(&waiter.mu, &waiter.cv);
    return picked;
}

typedef struct { LFMu mu; LFCv cv; size_t width; bool ready; unsigned char *data; } LFFuture;
void *lf_llvm_future_new(int32_t elem_bytes) {
    LFFuture *f = (LFFuture *)lf_alloc(sizeof(*f));
    lf_mu_init(&f->mu); lf_cv_init(&f->cv);
    f->width = elem_bytes > 0 ? (size_t)elem_bytes : 1;
    f->data = (unsigned char *)lf_alloc(f->width);
    return f;
}
void lf_llvm_future_complete(void *fut, const void *value) {
    LFFuture *f = (LFFuture *)fut;
    lf_mu_lock(&f->mu); memcpy(f->data, value, f->width); f->ready = true;
    lf_cv_wake(&f->cv); lf_mu_unlock(&f->mu);
}
void lf_llvm_future_await(void *fut, void *out) {
    LFFuture *f = (LFFuture *)fut;
    lf_mu_lock(&f->mu);
    while (!f->ready) lf_job_wait(&f->cv, &f->mu);
    memcpy(out, f->data, f->width); lf_mu_unlock(&f->mu);
}

// Only after the producer has published its value and the last private
// await has copied it out under the same lock.
void lf_llvm_future_free(void *ptr) {
    LFFuture *f = (LFFuture *)ptr;
    lf_wait_destroy(&f->mu, &f->cv);
    free(f->data);
    free(f);
}

// Preserve the public pointer ABI and sequential consistency. On native
// x86-64 these C11 operations lower to loads, xchg and lock xadd.
#include <stdatomic.h>
typedef struct { _Atomic(int32_t) value; } LFAtomic;
void *lf_llvm_atomic_new_i32(int32_t value) {
    LFAtomic *a = (LFAtomic *)lf_alloc(sizeof(*a));
    atomic_init(&a->value, value);
    return a;
}
int32_t lf_llvm_atomic_load_i32(void *a0) {
    return atomic_load_explicit(&((LFAtomic *)a0)->value, memory_order_seq_cst);
}
void lf_llvm_atomic_store_i32(void *a0, int32_t v) {
    atomic_store_explicit(&((LFAtomic *)a0)->value, v, memory_order_seq_cst);
}
// The private completion channel has one slot per sender. No sender
// can wait for space. Each worker finishes all counter accesses before
// its final send unlocks the channel, observed by the joining receiver.
void lf_llvm_parallel_done_free(void *ptr) {
    LFChan *c = (LFChan *)ptr;
    lf_wait_destroy(&c->mu, &c->cv);
    free(c->data);
    free(c);
}
void lf_llvm_parallel_counter_free(void *ptr) {
    free(ptr);
}
void lf_llvm_atomic_free(void *ptr) { free(ptr); }
void lf_llvm_channel_free(void *ptr) { lf_llvm_parallel_done_free(ptr); }
void lf_llvm_sleep_ms(int32_t ms) {
    if (ms <= 0) return;
#ifdef _WIN32
    Sleep((DWORD)ms);
#else
    struct timespec remaining = {ms / 1000, (ms % 1000) * 1000000L};
    while (nanosleep(&remaining, &remaining) && errno == EINTR) {}
#endif
}
int32_t lf_llvm_atomic_add_i32(void *a0, int32_t v) {
    return atomic_fetch_add_explicit(&((LFAtomic *)a0)->value, v, memory_order_seq_cst);
}

typedef struct { LFMu mu; size_t width; unsigned char *data; } LFMutex;
void *lf_llvm_mutex_new(int32_t bytes, const void *initial) {
    LFMutex *m = (LFMutex *)lf_alloc(sizeof(*m)); lf_mu_init(&m->mu);
    m->width = bytes > 0 ? (size_t)bytes : 1;
    m->data = (unsigned char *)lf_alloc(m->width); memcpy(m->data, initial, m->width); return m;
}
void lf_llvm_mutex_free(void *ptr) {
    LFMutex *m = (LFMutex *)ptr;
#if defined(_WIN32)
    DeleteCriticalSection(&m->mu);
#elif !defined(__wasi__)
    pthread_mutex_destroy(&m->mu);
#endif
    free(m->data);
    free(m);
}
void lf_llvm_mutex_lock(void *m0) { lf_job_lock(&((LFMutex *)m0)->mu); }
void lf_llvm_mutex_unlock(void *m0) { lf_mu_unlock(&((LFMutex *)m0)->mu); }
void lf_llvm_mutex_get(void *m0, void *out) {
    LFMutex *m = (LFMutex *)m0; lf_job_lock(&m->mu);
    memcpy(out, m->data, m->width); lf_mu_unlock(&m->mu);
}
void lf_llvm_mutex_set(void *m0, const void *value) {
    LFMutex *m = (LFMutex *)m0; lf_job_lock(&m->mu);
    memcpy(m->data, value, m->width); lf_mu_unlock(&m->mu);
}

typedef struct LFJob { _Alignas(max_align_t) void (*fn)(void *); void *arg; struct LFJob *next; } LFJob;
static LFJob *lf_rt_head, *lf_rt_tail;
static void lf_rt_enqueue(LFJob *j);

// Legacy callers keep ownership of their argument pointer.
void lf_llvm_rt_spawn(void (*fn)(void *), void *arg) {
    LFJob *j = lf_alloc(sizeof(*j));
    j->fn = fn; j->arg = arg;
    lf_rt_enqueue(j);
}

// The job and its aligned capture storage share a single allocation.
// Both native and cooperative workers release it after the callback.
void *lf_llvm_rt_alloc(size_t size) {
    if (size > SIZE_MAX - sizeof(LFJob)) abort();
    LFJob *job = malloc(sizeof(LFJob) + size);
    if (!job) abort();
    return job + 1;
}
void lf_llvm_rt_spawn_owned(void (*fn)(void *), void *payload) {
    LFJob *job = (LFJob *)payload - 1;
    job->fn = fn; job->arg = payload; job->next = NULL;
    lf_rt_enqueue(job);
}
#ifdef __wasi__
static void lf_run_one(void) {
    LFJob *j = lf_rt_head;
    if (!j) { fputs("WASI cooperative wait cannot make progress\n", stderr); abort(); }
    lf_rt_head = j->next;
    if (!lf_rt_head) lf_rt_tail = NULL;
    ++lf_job_depth; j->fn(j->arg); --lf_job_depth; free(j);
}
void lf_llvm_rt_init(void) {}
static void lf_rt_enqueue(LFJob *j) {
    if (lf_rt_tail) lf_rt_tail->next = j; else lf_rt_head = j;
    lf_rt_tail = j;
}
void lf_llvm_rt_join_all(void) { while (lf_rt_head) lf_run_one(); }
#else
static LFMu lf_rt_mu;
// Workers wait for jobs independently of the thread draining the pool.
static LFCv lf_rt_cv, lf_rt_work;
static bool lf_rt_stopping;
static int lf_rt_pending, lf_rt_workers, lf_rt_running, lf_rt_blocked;
#ifdef _WIN32
static DWORD WINAPI lf_rt_worker(LPVOID ignored)
#else
static void *lf_rt_worker(void *ignored)
#endif
{
    (void)ignored;
    lf_mu_lock(&lf_rt_mu);
    for (;;) {
        while (!lf_rt_stopping && (!lf_rt_head || lf_rt_running >= lf_rt_target + lf_rt_blocked))
            lf_cv_wait(&lf_rt_work, &lf_rt_mu);
        LFJob *j = lf_rt_head;
        if (!j) {
            --lf_rt_workers; lf_cv_wake(&lf_rt_cv); lf_mu_unlock(&lf_rt_mu); break;
        }
        ++lf_rt_running;
        lf_rt_head = j->next;
        if (!lf_rt_head) lf_rt_tail = NULL;
        lf_track_waits = lf_rt_target < 256;
        lf_mu_unlock(&lf_rt_mu);
        j->fn(j->arg);
        lf_track_waits = false;
        free(j);
        lf_mu_lock(&lf_rt_mu);
        // Keep the lock through the next dequeue or condition wait.
        --lf_rt_running;
        if (--lf_rt_pending == 0) lf_cv_wake(&lf_rt_cv);
    }
#ifdef _WIN32
    return 0;
#else
    return NULL;
#endif
}
static void lf_rt_init_target(int fallback) {
    lf_mu_init(&lf_rt_mu); lf_cv_init(&lf_rt_cv); lf_cv_init(&lf_rt_work);
    // A soft target, not a thread cap: blocked jobs can require helpers.
    const char *value = getenv("LANFLOW_WORKERS");
    int n = 0;
    if (value) {
        while (*value >= '0' && *value <= '9' && n <= 256)
            n = n * 10 + (*value++ - '0');
        if (*value) n = 0;
    }
    bool configured = n >= 1 && n <= 256;
    lf_rt_auto = !configured && fallback < 256;
    lf_rt_target = configured ? n : fallback;
}
void lf_llvm_rt_init(void) { lf_rt_init_target(256); }
void lf_llvm_rt_init_small(void) { lf_rt_init_target(4); }

// Called with the queue mutex held. Workers never hold it during callbacks.
static void lf_rt_grow(void) {
    if (lf_rt_workers < lf_rt_pending && lf_rt_workers < 256 &&
            lf_rt_workers < lf_rt_target + lf_rt_blocked) {
        ++lf_rt_workers;
#ifdef _WIN32
        HANDLE h = CreateThread(NULL, 0, lf_rt_worker, NULL, 0, NULL);
        if (!h) abort();
        CloseHandle(h);
#else
        pthread_t t;
        if (pthread_create(&t, NULL, lf_rt_worker, NULL) != 0) abort();
        pthread_detach(t);
#endif
    }
}

static void lf_blocked(int delta) {
    lf_mu_lock(&lf_rt_mu);
    if (lf_rt_auto) {
        // The small-task hint assumes runnable work. On the first real
        // worker wait, restore ordinary growth for the rest of this pool.
        // Already queued jobs may depend on each other, so cover the backlog.
        lf_track_waits = false;
        if (lf_rt_target < 256) {
            lf_rt_target = 256;
            while (lf_rt_workers < lf_rt_pending && lf_rt_workers < 256)
                lf_rt_grow();
            if (lf_rt_head) lf_cv_wake(&lf_rt_work);
        }
        lf_mu_unlock(&lf_rt_mu);
        return;
    }
    lf_rt_blocked += delta;
    if (delta > 0 && lf_rt_head) {
        lf_rt_grow();
        lf_cv_wake(&lf_rt_work);
    }
    lf_mu_unlock(&lf_rt_mu);
}

static void lf_rt_enqueue(LFJob *j) {
    lf_mu_lock(&lf_rt_mu);
    bool was_empty = !lf_rt_head;
    if (lf_rt_tail) lf_rt_tail->next = j; else lf_rt_head = j;
    lf_rt_tail = j; ++lf_rt_pending;
    // A burst needs one notification, even when several jobs arrive together.
    // Running workers recheck the queue under this lock. New workers
    // inspect it before waiting, so only existing idle workers need a wake.
    if (was_empty && lf_rt_workers > lf_rt_running)
        lf_cv_wake(&lf_rt_work);
    lf_rt_grow();
    lf_mu_unlock(&lf_rt_mu);
}
void lf_llvm_rt_join_all(void) {
    lf_mu_lock(&lf_rt_mu);
    while (lf_rt_pending) lf_cv_wait(&lf_rt_cv, &lf_rt_mu);
    lf_rt_stopping = true;
    lf_cv_wake(&lf_rt_work);
    while (lf_rt_workers) lf_cv_wait(&lf_rt_cv, &lf_rt_mu);
    lf_rt_stopping = false;
    lf_mu_unlock(&lf_rt_mu);
}
#endif
'''
