"""Small C11 ABI for native LLVM Map and concurrency lowering."""

LLVM_RUNTIME_C = r'''
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#ifdef _WIN32
#include <windows.h>
typedef CRITICAL_SECTION LFMu;
typedef CONDITION_VARIABLE LFCv;
static void lf_mu_init(LFMu *m) { InitializeCriticalSection(m); }
static void lf_mu_lock(LFMu *m) { EnterCriticalSection(m); }
static void lf_mu_unlock(LFMu *m) { LeaveCriticalSection(m); }
static void lf_cv_init(LFCv *c) { InitializeConditionVariable(c); }
static void lf_cv_wait(LFCv *c, LFMu *m) { SleepConditionVariableCS(c, m, INFINITE); }
static void lf_cv_wake(LFCv *c) { WakeAllConditionVariable(c); }
static void lf_pause(void) { Sleep(1); }
#else
#include <pthread.h>
#include <time.h>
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
static void lf_pause(void) { struct timespec t = {0, 1000000}; nanosleep(&t, NULL); }
#endif
static void *lf_alloc(size_t n) { void *p = calloc(1, n ? n : 1); if (!p) abort(); return p; }

typedef struct { uint64_t hash; char *text; int32_t number; unsigned char *value; bool used; } LFMapEntry;
typedef struct { int32_t text_key, width, size, cap; LFMapEntry *entries; } LFMap;
static uint64_t lf_hash(const void *key, int text) {
    uint64_t h = UINT64_C(1469598103934665603);
    if (text) {
        const unsigned char *s = (const unsigned char *)*(const char *const *)key;
        while (*s) { h = (h ^ *s++) * UINT64_C(1099511628211); }
    } else {
        const unsigned char *s = (const unsigned char *)key;
        for (size_t i = 0; i < sizeof(int32_t); ++i) h = (h ^ s[i]) * UINT64_C(1099511628211);
    }
    return h;
}
static LFMapEntry *lf_map_find(LFMap *m, const void *key, uint64_t h) {
    size_t i = (size_t)(h & (uint64_t)(m->cap - 1));
    for (;;) {
        LFMapEntry *e = &m->entries[i];
        if (!e->used || (e->hash == h && (m->text_key
            ? strcmp(e->text, *(const char *const *)key) == 0
            : e->number == *(const int32_t *)key))) return e;
        i = (i + 1) & (size_t)(m->cap - 1);
    }
}
static void lf_map_grow(LFMap *m) {
    LFMapEntry *old = m->entries;
    int32_t oldcap = m->cap;
    m->cap *= 2;
    m->entries = (LFMapEntry *)lf_alloc((size_t)m->cap * sizeof(LFMapEntry));
    for (int32_t i = 0; i < oldcap; ++i) if (old[i].used) {
        LFMapEntry *e = lf_map_find(m, m->text_key ? (const void *)&old[i].text : (const void *)&old[i].number, old[i].hash);
        *e = old[i];
    }
    free(old);
}
void *lf_llvm_map_new(int32_t key_is_text, int32_t val_bytes) {
    LFMap *m = (LFMap *)lf_alloc(sizeof(*m));
    m->text_key = key_is_text; m->width = val_bytes > 0 ? val_bytes : 1; m->cap = 16;
    m->entries = (LFMapEntry *)lf_alloc((size_t)m->cap * sizeof(LFMapEntry));
    return m;
}
void lf_llvm_map_set(void *map, const void *key, const void *value) {
    LFMap *m = (LFMap *)map;
    if ((m->size + 1) * 10 >= m->cap * 7) lf_map_grow(m);
    uint64_t h = lf_hash(key, m->text_key);
    LFMapEntry *e = lf_map_find(m, key, h);
    if (!e->used) {
        e->used = true; e->hash = h; ++m->size;
        if (m->text_key) {
            const char *s = *(const char *const *)key;
            e->text = (char *)lf_alloc(strlen(s) + 1);
            strcpy(e->text, s);
        } else e->number = *(const int32_t *)key;
        e->value = (unsigned char *)lf_alloc((size_t)m->width);
    }
    memcpy(e->value, value, (size_t)m->width);
}
bool lf_llvm_map_get(void *map, const void *key, void *out) {
    LFMap *m = (LFMap *)map;
    LFMapEntry *e = lf_map_find(m, key, lf_hash(key, m->text_key));
    if (e->used) memcpy(out, e->value, (size_t)m->width);
    else memset(out, 0, (size_t)m->width);
    return e->used;
}
int32_t lf_llvm_map_len(void *map) { return ((LFMap *)map)->size; }

typedef struct { LFMu mu; LFCv cv; size_t width, cap, head, size; bool closed; unsigned char *data; } LFChan;
void *lf_llvm_chan_new(int32_t cap, int32_t elem_bytes) {
    LFChan *c = (LFChan *)lf_alloc(sizeof(*c));
    lf_mu_init(&c->mu); lf_cv_init(&c->cv);
    c->cap = cap > 0 ? (size_t)cap : 1; c->width = elem_bytes > 0 ? (size_t)elem_bytes : 1;
    c->data = (unsigned char *)lf_alloc(c->cap * c->width);
    return c;
}
void lf_llvm_chan_send(void *ch, const void *value) {
    LFChan *c = (LFChan *)ch;
    lf_mu_lock(&c->mu);
    while (c->size == c->cap && !c->closed) lf_cv_wait(&c->cv, &c->mu);
    if (c->closed) { lf_mu_unlock(&c->mu); fputs("send on closed channel\n", stderr); abort(); }
    memcpy(c->data + ((c->head + c->size) % c->cap) * c->width, value, c->width);
    ++c->size; lf_cv_wake(&c->cv);
    lf_mu_unlock(&c->mu);
}
void lf_llvm_chan_recv(void *ch, void *out) {
    LFChan *c = (LFChan *)ch;
    lf_mu_lock(&c->mu);
    while (!c->size && !c->closed) lf_cv_wait(&c->cv, &c->mu);
    if (c->size) {
        memcpy(out, c->data + c->head * c->width, c->width);
        c->head = (c->head + 1) % c->cap; --c->size; lf_cv_wake(&c->cv);
    } else memset(out, 0, c->width);
    lf_mu_unlock(&c->mu);
}
void lf_llvm_chan_close(void *ch) {
    LFChan *c = (LFChan *)ch;
    lf_mu_lock(&c->mu); c->closed = true; lf_cv_wake(&c->cv); lf_mu_unlock(&c->mu);
}
int32_t lf_llvm_select_pick(void *array, int32_t count, int32_t has_default) {
    LFChan **chans = (LFChan **)array;
    for (;;) {
        for (int32_t i = 0; i < count; ++i) {
            LFChan *c = chans[i];
            lf_mu_lock(&c->mu);
            bool ready = c->size > 0;
            lf_mu_unlock(&c->mu);
            if (ready) return i;
        }
        if (has_default) return -1;
        lf_pause();
    }
}
void lf_llvm_select_take(void *ch, void *out) { if (ch) lf_llvm_chan_recv(ch, out); }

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
    while (!f->ready) lf_cv_wait(&f->cv, &f->mu);
    memcpy(out, f->data, f->width); lf_mu_unlock(&f->mu);
}

typedef struct { LFMu mu; int32_t value; } LFAtomic;
void *lf_llvm_atomic_new_i32(int32_t value) {
    LFAtomic *a = (LFAtomic *)lf_alloc(sizeof(*a)); lf_mu_init(&a->mu); a->value = value; return a;
}
int32_t lf_llvm_atomic_load_i32(void *a0) {
    LFAtomic *a = (LFAtomic *)a0; lf_mu_lock(&a->mu);
    int32_t v = a->value; lf_mu_unlock(&a->mu); return v;
}
void lf_llvm_atomic_store_i32(void *a0, int32_t v) {
    LFAtomic *a = (LFAtomic *)a0; lf_mu_lock(&a->mu); a->value = v; lf_mu_unlock(&a->mu);
}
int32_t lf_llvm_atomic_add_i32(void *a0, int32_t v) {
    LFAtomic *a = (LFAtomic *)a0; lf_mu_lock(&a->mu);
    int32_t old = a->value; a->value += v; lf_mu_unlock(&a->mu); return old;
}

typedef struct { LFMu mu; size_t width; unsigned char *data; } LFMutex;
void *lf_llvm_mutex_new(int32_t bytes, const void *initial) {
    LFMutex *m = (LFMutex *)lf_alloc(sizeof(*m)); lf_mu_init(&m->mu);
    m->width = bytes > 0 ? (size_t)bytes : 1;
    m->data = (unsigned char *)lf_alloc(m->width); memcpy(m->data, initial, m->width); return m;
}
void lf_llvm_mutex_lock(void *m0) { lf_mu_lock(&((LFMutex *)m0)->mu); }
void lf_llvm_mutex_unlock(void *m0) { lf_mu_unlock(&((LFMutex *)m0)->mu); }
void lf_llvm_mutex_get(void *m0, void *out) {
    LFMutex *m = (LFMutex *)m0; lf_mu_lock(&m->mu);
    memcpy(out, m->data, m->width); lf_mu_unlock(&m->mu);
}
void lf_llvm_mutex_set(void *m0, const void *value) {
    LFMutex *m = (LFMutex *)m0; lf_mu_lock(&m->mu);
    memcpy(m->data, value, m->width); lf_mu_unlock(&m->mu);
}

typedef struct LFJob { void (*fn)(void *); void *arg; struct LFJob *next; } LFJob;
static LFMu lf_rt_mu;
static LFCv lf_rt_cv;
static LFJob *lf_rt_head, *lf_rt_tail;
static int lf_rt_pending, lf_rt_workers;
#ifdef _WIN32
static DWORD WINAPI lf_rt_worker(LPVOID ignored)
#else
static void *lf_rt_worker(void *ignored)
#endif
{
    (void)ignored;
    for (;;) {
        lf_mu_lock(&lf_rt_mu);
        LFJob *j = lf_rt_head;
        if (!j) {
            --lf_rt_workers; lf_cv_wake(&lf_rt_cv); lf_mu_unlock(&lf_rt_mu); break;
        }
        lf_rt_head = j->next;
        if (!lf_rt_head) lf_rt_tail = NULL;
        lf_mu_unlock(&lf_rt_mu);
        j->fn(j->arg); free(j);
        lf_mu_lock(&lf_rt_mu); --lf_rt_pending; lf_cv_wake(&lf_rt_cv); lf_mu_unlock(&lf_rt_mu);
    }
#ifdef _WIN32
    return 0;
#else
    return NULL;
#endif
}
void lf_llvm_rt_init(void) { lf_mu_init(&lf_rt_mu); lf_cv_init(&lf_rt_cv); }
void lf_llvm_rt_spawn(void (*fn)(void *), void *arg) {
    LFJob *j = (LFJob *)lf_alloc(sizeof(*j)); j->fn = fn; j->arg = arg;
    lf_mu_lock(&lf_rt_mu);
    if (lf_rt_tail) lf_rt_tail->next = j; else lf_rt_head = j;
    lf_rt_tail = j; ++lf_rt_pending;
    if (lf_rt_workers < lf_rt_pending && lf_rt_workers < 256) {
        ++lf_rt_workers;
#ifdef _WIN32
        HANDLE h = CreateThread(NULL, 0, lf_rt_worker, NULL, 0, NULL);
        if (!h) abort(); CloseHandle(h);
#else
        pthread_t t;
        if (pthread_create(&t, NULL, lf_rt_worker, NULL) != 0) abort();
        pthread_detach(t);
#endif
    }
    lf_mu_unlock(&lf_rt_mu);
}
void lf_llvm_rt_join_all(void) {
    lf_mu_lock(&lf_rt_mu);
    while (lf_rt_pending) lf_cv_wait(&lf_rt_cv, &lf_rt_mu);
    lf_mu_unlock(&lf_rt_mu);
}
'''
