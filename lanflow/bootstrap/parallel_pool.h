/* Optional direct-runtime experiment. Only the parallel-for join uses this
   pool. Nested/concurrent teams fall back to independent OS threads. Async,
   spawn, channel producers and pipeline stages never queue behind a parent. */
#ifndef LF_PARALLEL_POOL_H
#define LF_PARALLEL_POOL_H
#if defined(LF_CHUNKS) && defined(LF_STEAL)
#error "Choose one independent-range scheduling experiment"
#endif
typedef struct {
    BThread thread;
    int ready;
    int32_t low, high;
    const char *error;
} LFSlot;

static struct {
    LFSlot slots[32];
    BV fn;
    int count, busy, pending, shutdown;
#if defined(LF_CHUNKS) || defined(LF_STEAL)
    int workers, chunk;
    int32_t first[32], last[32];
#endif
} lf_team;

static void lf_range(BV fn, int32_t first, int32_t last) {
    BV args = b_group(B_ARRAY,2);
    args.items[0] = bi(first);
    args.items[1] = bi(last);
    (void)b_invoke(fn,args);
}

#if defined(LF_CHUNKS) || defined(LF_STEAL)
/* Claim from the head of the owner's range, or from another worker's tail.
   Both experimental schedulers require independent, non-blocking iterations.
   Only enable these variants for the explicitly selected benchmarks. */
static int lf_claim(int owner, int32_t *lo, int32_t *hi) {
    b_lock();
#ifdef LF_CHUNKS
    const int queues = 1;
    owner = 0;
#else
    const int queues = lf_team.workers;
#endif
    for (int k=0; k<queues; ++k) {
        int q = (owner+k)%queues;
        int32_t a = lf_team.first[q], b = lf_team.last[q];
        if (a >= b) continue;
        int32_t step = lf_team.chunk;
        if ((int64_t)b-a < step) step = b-a;
        if (!k) {
            *lo = a;
            *hi = lf_team.first[q] = a+step;
        } else {
            *lo = lf_team.last[q] = b-step;
            *hi = b;
        }
        b_unlock();
        return 1;
    }
    b_unlock();
    return 0;
}
#endif

#ifdef _WIN32
static DWORD WINAPI lf_pool_worker(void *arg) {
#else
static void *lf_pool_worker(void *arg) {
#endif
    LFSlot *slot = arg;
    b_lock();
    for (;;) {
        while (!slot->ready && !lf_team.shutdown) b_wait();
        if (lf_team.shutdown) break;
        slot->ready = 0;
        BV fn = lf_team.fn;
        b_unlock();
        b_error = NULL;
#if defined(LF_CHUNKS) || defined(LF_STEAL)
        if (lf_team.chunk) {
            int32_t lo,hi;
            while (!b_error && lf_claim((int)(slot-lf_team.slots),&lo,&hi))
                lf_range(fn,lo,hi);
        } else
#endif
        lf_range(fn,slot->low,slot->high);
        b_lock();
        slot->error = b_error;
        b_error = NULL;
        if (!--lf_team.pending) b_wake();
    }
    b_heap = NULL;
    b_unlock();
    return 0;
}

static int lf_pool_run(BV fn, int32_t lo, int32_t hi, int workers) {
    b_lock();
    if (lf_team.busy || lf_team.shutdown) {
        b_unlock();
        return 0;
    }
    lf_team.busy = 1;
    for (; lf_team.count < workers; ++lf_team.count) {
        LFSlot *slot = &lf_team.slots[lf_team.count];
#ifdef _WIN32
        slot->thread = CreateThread(NULL,0,lf_pool_worker,slot,0,NULL);
        if (!slot->thread) b_fail("pool thread creation failed");
#else
        if (pthread_create(&slot->thread,NULL,lf_pool_worker,slot))
            b_fail("pool thread creation failed");
#endif
    }
    lf_team.fn = fn;
    lf_team.pending = workers;
    for (int i=0; i<workers; ++i) {
        LFSlot *slot = &lf_team.slots[i];
        slot->low = lf_partition(lo,hi,i,workers);
        slot->high = lf_partition(lo,hi,i+1,workers);
        slot->ready = 1;
#ifdef LF_STEAL
        lf_team.first[i] = slot->low;
        lf_team.last[i] = slot->high;
#endif
    }
#if defined(LF_CHUNKS) || defined(LF_STEAL)
    lf_team.workers = workers;
    lf_team.chunk = (int64_t)hi-lo >= workers*32 ? 8 : 0;
#ifdef LF_CHUNKS
    lf_team.first[0] = lo;
    lf_team.last[0] = hi;
#endif
#endif
    b_wake();
    while (lf_team.pending) b_wait();
    for (int i=0; i<workers; ++i)
        if (!b_error) b_error = lf_team.slots[i].error;
    lf_team.fn = bi(0);
    lf_team.busy = 0;
    b_wake();
    b_unlock();
    return 1;
}

static void lf_pool_stop(void) {
    b_lock();
    while (lf_team.busy) b_wait();
    lf_team.shutdown = 1;
    b_wake();
    b_unlock();
    for (int i=0; i<lf_team.count; ++i) {
        BThread thread = lf_team.slots[i].thread;
#ifdef _WIN32
        if (WaitForSingleObject(thread,INFINITE)!=WAIT_OBJECT_0 || !CloseHandle(thread))
            b_fail("pool join failed");
#else
        if (pthread_join(thread,NULL)) b_fail("pool join failed");
#endif
    }
    memset(&lf_team,0,sizeof lf_team);
}
#endif
