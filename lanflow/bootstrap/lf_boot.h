/* C11 runtime for the single-process bootstrap subset. All heap storage is
   owned by the invocation. Values share maps/arrays and immutable record data. */
#ifndef LF_BOOT_H
#define LF_BOOT_H
#ifndef _WIN32
#ifndef _POSIX_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#endif
#endif
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>
#include <time.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>
#include <shellapi.h>
typedef SRWLOCK BMutex;
static inline int b_mutex_init(BMutex *m){InitializeSRWLock(m);return 0;}
static inline void b_mutex_free(BMutex *m){(void)m;}
/* A queue mutex protects short state transitions. Give a concurrently
   running owner a bounded opportunity to release it, then block normally.
   Cache the process-affinity hint on first contention per calling thread.
   A later affinity change affects the hint only, never lock semantics.
   Condition-variable waits for full/empty queues do not spin. */
static inline void b_native_lock(BMutex *m){
    if(TryAcquireSRWLockExclusive(m))return;
    static _Thread_local int can_spin;
    if(!can_spin){
        DWORD_PTR process_mask=0,system_mask=0;
        int ok=GetProcessAffinityMask(GetCurrentProcess(),&process_mask,&system_mask);
        can_spin=ok && (process_mask&(process_mask-1)) ? 1 : -1;
    }
    if(can_spin>0)for(int i=0;i<63;i++){
        YieldProcessor();
        if(TryAcquireSRWLockExclusive(m))return;
    }
    AcquireSRWLockExclusive(m);
}
static inline void b_native_unlock(BMutex *m){ReleaseSRWLockExclusive(m);}
typedef HANDLE BThread;
static SRWLOCK b_mu=SRWLOCK_INIT;
static CONDITION_VARIABLE b_cv=CONDITION_VARIABLE_INIT;
static inline void b_lock(void){AcquireSRWLockExclusive(&b_mu);}
static inline void b_unlock(void){ReleaseSRWLockExclusive(&b_mu);}
static inline void b_wait(void){SleepConditionVariableSRW(&b_cv,&b_mu,INFINITE,0);}
static inline void b_wake(void){WakeAllConditionVariable(&b_cv);}
typedef CONDITION_VARIABLE BNotify;
#define B_NOTIFY_INIT CONDITION_VARIABLE_INIT
static inline int b_notify_init(BNotify *c){InitializeConditionVariable(c);return 0;}
static inline void b_notify_free(BNotify *c){(void)c;}
static inline void b_notify_wait(BNotify *c,BMutex *m){SleepConditionVariableSRW(c,m,INFINITE,0);}
static inline void b_notify_one(BNotify *c){WakeConditionVariable(c);}
static inline void b_notify_all(BNotify *c){WakeAllConditionVariable(c);}
#else
#include <pthread.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
typedef pthread_mutex_t BMutex;
static inline int b_mutex_init(BMutex *m){return pthread_mutex_init(m,NULL);}
static inline void b_mutex_free(BMutex *m){pthread_mutex_destroy(m);}
static inline void b_native_lock(BMutex *m){pthread_mutex_lock(m);}
static inline void b_native_unlock(BMutex *m){pthread_mutex_unlock(m);}
typedef pthread_t BThread;
static pthread_mutex_t b_mu=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t b_cv=PTHREAD_COND_INITIALIZER;
static inline void b_lock(void){pthread_mutex_lock(&b_mu);}
static inline void b_unlock(void){pthread_mutex_unlock(&b_mu);}
static inline void b_wait(void){pthread_cond_wait(&b_cv,&b_mu);}
static inline void b_wake(void){pthread_cond_broadcast(&b_cv);}
typedef pthread_cond_t BNotify;
#define B_NOTIFY_INIT PTHREAD_COND_INITIALIZER
static inline int b_notify_init(BNotify *c){return pthread_cond_init(c,NULL);}
static inline void b_notify_free(BNotify *c){pthread_cond_destroy(c);}
static inline void b_notify_wait(BNotify *c,BMutex *m){pthread_cond_wait(c,m);}
static inline void b_notify_one(BNotify *c){pthread_cond_signal(c);}
static inline void b_notify_all(BNotify *c){pthread_cond_broadcast(c);}
#endif
typedef struct BBlock {
    struct BBlock *prev, *idle;
    size_t left;
#ifdef LF_ARENA_STATS
    size_t capacity, requested;
#endif
    max_align_t align;
    unsigned char data[];
} BBlock;
static BBlock *b_blocks, *b_idle;
static _Thread_local BBlock *b_heap;
static inline void b_sock_drain(void);
static inline void b_channel_drain(void);
#ifdef LF_DIRECT_PRIVATE_MAPS
static inline void b_private_map_drain(void);
#endif
static inline void b_finish(void) {
    b_sock_drain();
    b_channel_drain();
#ifdef LF_DIRECT_PRIVATE_MAPS
    b_private_map_drain();
#endif
    b_idle=NULL;
    b_heap=NULL;
    while(b_blocks){ BBlock *p=b_blocks; b_blocks=p->prev; free(p); }
}
static inline _Noreturn void b_fail(const char *msg){ fprintf(stderr,"bootstrap: %s\n",msg); fflush(stderr); _Exit(70); }
static inline void *b_alloc(size_t count, size_t size){
    size_t a=_Alignof(max_align_t);
    if(!size || count>(SIZE_MAX-sizeof(BBlock)-a)/size) b_fail("allocation overflow");
    size_t n=(count*size+a-1)/a*a;
    if(!b_heap || b_heap->left<n){
        size_t cap=n>65536?n:65536;
        BBlock *p=calloc(1,sizeof(BBlock)+cap);
        if(!p) b_fail("out of memory");
#ifdef LF_ARENA_STATS
        p->capacity=cap;
#endif
        b_lock();p->prev=b_blocks;b_blocks=p;b_unlock();
        /* Full-size allocations have no free tail. Keep the worker's
           partially filled small block available for its next request. */
        if(n==cap){
#ifdef LF_ARENA_STATS
            p->requested=count*size;
#endif
            return p->data;
        }
        p->left=cap;b_heap=p;
    }
#ifdef LF_ARENA_STATS
    b_heap->requested+=count*size;
#endif
    b_heap->left-=n;
    return b_heap->data+b_heap->left;
}
typedef struct BV BV;
typedef struct BD BD;
struct BV { int kind, len; union { int32_t i; uint64_t u64; double f; BV (*fn)(BV,BV); void *ptr; const char *s; BV *items; BD *dict; }; };
#ifdef LF_STDLIB
/* These pure functions cannot allocate, acquire locks or suspend. */
extern uint32_t lfcore_key_text(const BV *);
extern uint32_t lfcore_key_word(uint32_t);
extern uint32_t lfcore_key_wide(uint64_t);
extern uint32_t lfcore_map_capacity(uint32_t, uint32_t);
extern int32_t lfcore_partition(int32_t, int32_t, int32_t, int32_t);
extern int32_t lfcore_receive(int32_t, int32_t, int32_t);
extern int32_t lfcore_send_state(int32_t, int32_t, int32_t);
extern int32_t lfcore_ack_state(int32_t, int32_t);
extern int32_t lfcore_close_count(int32_t, int32_t);
extern int32_t lfcore_slice_bound(int32_t, int32_t);
extern int32_t lfcore_buffer_status(int32_t, int32_t);
extern int32_t lfcore_next_slot(int32_t, int32_t);
extern uint32_t lfcore_select_index(uint32_t, uint32_t, uint32_t);
#endif
enum { B_INT, B_BOOL, B_TEXT, B_BYTES, B_RECORD, B_ENUM, B_ARRAY, B_MAP, B_OK, B_ERR, B_REF, B_MUT, B_FLOAT, B_FN, B_TASK, B_CHANNEL, B_UINT, B_CANCEL, B_UINT64 };
static inline BV bi(int32_t i){return (BV){B_INT,0,.i=i};}
static inline BV bu(uint32_t i){return (BV){B_UINT,0,.i=(int32_t)i};}
static inline BV bu64(uint64_t i){return (BV){B_UINT64,0,.u64=i};}
static inline BV b_checked_uint(BV x,int bits){
    if(x.i<0 || (bits<32 && (uint32_t)x.i>=(1u<<bits)))b_fail("integer out of range");
    return bits==64?bu64((uint64_t)x.i):bu((uint32_t)x.i);
}
static inline BV b_unum64(const char *s){
    return bu64(strtoull(s,NULL,s[0]=='0'&&(s[1]=='x'||s[1]=='X')?16:10));
}
static inline BV bf(double x){return (BV){B_FLOAT,0,.f=x};}
static inline BV b_sat_i32(double x){
    if(x!=x)return bi(0);
    if(x>=2147483647.0)return bi(INT32_MAX);
    if(x<=-2147483648.0)return bi(INT32_MIN);
    return bi((int32_t)x);
}
static inline BV b_fdiv(BV x,BV y){
    if(y.f==0.0)b_fail("division by zero");
    return bf(x.f/y.f);
}
static inline BV bb(int i){return (BV){B_BOOL,0,.i=!!i};}
static inline BV bt(const char *s){size_t n=strlen(s);if(n>INT_MAX)b_fail("long text");return (BV){B_TEXT,(int)n,.s=s};}
static inline BV b_num(const char *s){return bi((int32_t)strtoul(s,NULL,s[0]=='0'&&(s[1]=='x'||s[1]=='X')?16:10));}
static inline BV b_unum(const char *s){return bu((uint32_t)strtoul(s,NULL,s[0]=='0'&&(s[1]=='x'||s[1]=='X')?16:10));}
static inline BV b_text_len(BV x){return bi(x.len);}
static inline BV b_text_byte_at(BV x,BV i){return bi(i.i>=0&&i.i<x.len?(unsigned char)x.s[i.i]:-1);}
static inline BV b_text_contains(BV x,BV y){return bb(strstr(x.s,y.s)!=NULL);}
static inline BV b_text_slice(BV x,BV lo,BV hi){
#ifdef LF_STDLIB
    int a=lfcore_slice_bound(lo.i,x.len),z=lfcore_slice_bound(hi.i,x.len);
#else
    int a=lo.i<0?0:lo.i, z=hi.i>x.len?x.len:hi.i;
#endif
    if(z<=a)return bt("");
    char *s=b_alloc((size_t)(z-a)+1,1);memcpy(s,x.s+a,z-a);return bt(s);
}
static inline BV b_concat(BV x,BV y){
    if(x.len>INT_MAX-y.len)b_fail("long text");
    char *s=b_alloc((size_t)x.len+y.len+1,1);
    memcpy(s,x.s,x.len);memcpy(s+x.len,y.s,y.len);return (BV){B_TEXT,x.len+y.len,.s=s};
}
static inline BV b_int_to_text(BV x){char *s=b_alloc(16,1);snprintf(s,16,"%d",x.i);return bt(s);}
static inline BV b_bytes_from_text(BV x){x.kind=B_BYTES;return x;}
static inline BV b_bytes_len(BV x){return bi(x.len);}
static inline BV b_bytes_at(BV x,BV i){return b_text_byte_at(x,i);}
static inline BV b_bytes_slice(BV x,BV lo,BV hi){
#ifdef LF_STDLIB
    int a=lfcore_slice_bound(lo.i,x.len),z=lfcore_slice_bound(hi.i,x.len);
#else
    int a=lo.i<0?0:lo.i,z=hi.i>x.len?x.len:hi.i;
#endif
    if(z<=a)return b_bytes_from_text(bt(""));
    return (BV){B_BYTES,z-a,.s=x.s+a};
}
static inline int b_cmp(BV x,BV y){
    if(x.kind!=y.kind)return x.kind-y.kind;
    if(x.kind==B_FLOAT)return x.f==y.f?0:(x.f<y.f?-1:1);
    if(x.kind==B_RECORD||x.kind==B_ENUM||x.kind==B_ARRAY||x.kind==B_OK||x.kind==B_ERR){
        if(x.len!=y.len)return (x.len>y.len)-(x.len<y.len);
        for(int i=0;i<x.len;i++){
            int diff=b_cmp(x.items[i],y.items[i]);
            if(diff)return diff;
        }
        return 0;
    }
    if(x.kind==B_TEXT||x.kind==B_BYTES){
        if(x.len<0||y.len<0)b_fail("invalid byte length");
        size_t n=(unsigned)(x.len<y.len?x.len:y.len);
        int r=memcmp(x.s,y.s,n);
        return r?r:(x.len>y.len)-(x.len<y.len);
    }
    if(x.kind==B_UINT64)return (x.u64>y.u64)-(x.u64<y.u64);
    if(x.kind==B_UINT){
        uint32_t a=(uint32_t)x.i,b=(uint32_t)y.i;
        return (a>b)-(a<b);
    }
    return (x.i>y.i)-(x.i<y.i);
}
static inline BV b_div(BV x,BV y,int rem){
    if(!y.i)b_fail("division by zero");
    return bi((int32_t)(rem?(int64_t)x.i%y.i:(int64_t)x.i/y.i));
}
static inline BV b_udiv(BV x,BV y,int rem){
    if(x.kind==B_UINT64){
        if(!y.u64)b_fail("division by zero");
        return bu64(rem?x.u64%y.u64:x.u64/y.u64);
    }
    if(!y.i)b_fail("division by zero");
    uint32_t a=(uint32_t)x.i,b=(uint32_t)y.i;
    return bu(rem?a%b:a/b);
}
static inline BV b_print(BV x){
    if(x.kind==B_TEXT)puts(x.s);
    else if(x.kind==B_FLOAT)printf("%g\n",x.f);
    else if(x.kind==B_BOOL)puts(x.i?"true":"false");
    else if(x.kind==B_UINT)printf("%u\n",(uint32_t)x.i);
    else if(x.kind==B_UINT64)printf("%llu\n",(unsigned long long)x.u64);
    else printf("%d\n",x.i);
    return bi(0);
}
static inline BV b_group(int kind,int count){
    return (BV){kind,count,.items=b_alloc((size_t)count,sizeof(BV))};
}
static inline BV b_field(BV v,int i){
    if(i<0||i>=v.len)b_fail("index out of range");
    return v.items[i];
}
static inline BV b_with(BV v,int i,BV val){
    if(i<0||i>=v.len)b_fail("record field");
    BV copy=b_group(v.kind,v.len);
    memcpy(copy.items,v.items,sizeof(BV)*v.len);copy.items[i]=val;return copy;
}
static inline BV b_closure(BV (*fn)(BV,BV),int n){
    BV f=b_group(B_FN,n+1); f.items[0].fn=fn;return f;
}
static inline BV b_invoke(BV f,BV args){
    if(f.kind!=B_FN)b_fail("not a closure");
    return f.items[0].fn(f,args);
}
static inline BV b_wrap(int tag,BV x){BV r=b_group(tag,1);r.items[0]=x;return r;}
static inline BV b_some(BV x){return b_wrap(B_OK,x);}
static inline BV b_none(void){return b_wrap(B_ERR,bt("unwrap called on none"));}
static inline BV b_ok(BV x){return b_some(x);}
static inline BV b_err(BV x){return b_wrap(B_ERR,x);}
static inline BV b_is_ok(BV x){return bb(x.kind==B_OK);}
static inline BV b_is_some(BV x){return b_is_ok(x);}
static _Thread_local const char *b_error;
static inline BV b_unwrap(BV x){
    if(x.kind==B_OK)return x.items[0];
    b_error=x.items[0].kind==B_TEXT?x.items[0].s:"unwrap failed";
    return bi(0);
}
static inline BV b_must(BV x){BV v=b_unwrap(x);if(b_error)b_fail(b_error);return v;}
// Option.none and Result.err share a tag. Only the typed Result unwrap
// formats the payload. Direct propagation with '?' keeps the original BV.
static inline BV b_unwrap_result(BV x){
    if(x.kind==B_OK)return x.items[0];
    BV v=x.items[0];
    const char *detail;
    char number[32];
    if(v.kind==B_TEXT)detail=v.s;
    else if(v.kind==B_BOOL)detail=v.i?"True":"False";
    else if(v.kind==B_INT){snprintf(number,sizeof number,"%d",v.i);detail=number;}
    else if(v.kind==B_UINT){snprintf(number,sizeof number,"%u",(uint32_t)v.i);detail=number;}
    else if(v.kind==B_UINT64){snprintf(number,sizeof number,"%llu",(unsigned long long)v.u64);detail=number;}
    else {b_error="unwrap failed";return bi(0);}
    b_error=b_concat(bt("unwrap called on err: "),bt(detail)).s;
    return bi(0);
}
static inline BV b_must_result(BV x){BV v=b_unwrap_result(x);if(b_error)b_fail(b_error);return v;}
typedef struct BTask {
    BV closure,result;
    const char *error;
    BThread thread;
    int joining, joined;
    struct BTask *prev, *next;
} BTask;
static BTask *b_tasks;
#ifdef _WIN32
static inline DWORD WINAPI b_worker(void *arg){
#else
static inline void *b_worker(void *arg){
#endif
    BTask *t=arg;
    /* Transfer only the never-allocated tail of a previous worker's block.
       Its published values remain owned by the process arena. */
    b_lock();
    if(b_idle){b_heap=b_idle;b_idle=b_idle->idle;}
    b_unlock();
    BV value=b_invoke(t->closure,bi(0));
    t->result=value;t->error=b_error;
    if(b_heap && b_heap->left>=_Alignof(max_align_t)){
        b_lock();b_heap->idle=b_idle;b_idle=b_heap;b_unlock();
    }
    b_heap=NULL;
    return 0;
}
static inline BV b_launch(BV closure){
    BTask *t=b_alloc(1,sizeof(*t));t->closure=closure;
#ifdef _WIN32
    t->thread=CreateThread(NULL,0,b_worker,t,0,NULL);
    if(!t->thread)b_fail("thread creation failed");
#else
    if(pthread_create(&t->thread,NULL,b_worker,t))b_fail("thread creation failed");
#endif
    b_lock();
    t->next=b_tasks;
    if(b_tasks)b_tasks->prev=t;
    b_tasks=t;
    b_unlock();
    return (BV){B_TASK,0,.ptr=t};
}
/* One waiter reaps the OS thread, other waiters share its result. A task
   stays registered until the join completes, including during shutdown. */
static inline void b_join_task(BTask *t){
    b_lock();
    while(t->joining && !t->joined)b_wait();
    if(t->joined){b_unlock();return;}
    t->joining=1;
    b_unlock();
#ifdef _WIN32
    if(WaitForSingleObject(t->thread,INFINITE)!=WAIT_OBJECT_0)b_fail("join failed");
    if(!CloseHandle(t->thread))b_fail("thread handle close failed");
#else
    if(pthread_join(t->thread,NULL))b_fail("join failed");
#endif
    b_lock();
    if(t->prev)t->prev->next=t->next;
    else b_tasks=t->next;
    if(t->next)t->next->prev=t->prev;
    t->prev=t->next=NULL;
    t->joined=1;
    b_wake();b_unlock();
}
static inline BV b_await(BV f){
    if(f.kind!=B_TASK)b_fail("not a future");
    BTask *t=f.ptr;
    b_join_task(t);
    /* Pipeline joins wait for every stage before propagating the first failure. */
    if(!b_error)b_error=t->error;
    return t->result;
}
static inline int b_status(BV x){
    for(;;){
        b_lock();BTask *t=b_tasks;b_unlock();
        if(!t)break;
        b_join_task(t);
    }
    if(b_error)b_fail(b_error);
    return x.i;
}
/* Lock hierarchy: channel mutexes in ascending uintptr_t order, then b_mu.
   A plain operation on an unobserved queue never needs b_mu. Queue state,
   observer registrations and plain condition waiters use q->mu. Compound
   sleepers and cancellation tokens use b_mu. Never hold b_mu while taking
   a queue mutex. The two locks overlap during registration (see select). */
typedef struct { BNotify cv; size_t n; } BWaitGroup;
typedef struct { BWaitGroup send,recv; } BChannelWaits;
typedef struct BChannel {
    BMutex mu;
    void (*private_close)(struct BChannel *); /* private pipeline transport, under mu */
    struct BChannel *next;
    BChannelWaits *waits;
    size_t observers;
    BV *buf;
    int cap,read,write,count,closed;
    uint64_t received;
    const char *stage_error;
} BChannel;
static BChannel *b_channels;
static BWaitGroup b_observers={B_NOTIFY_INIT,0};
static inline void b_group_wait(BWaitGroup *g,BMutex *m){
    g->n++;b_notify_wait(&g->cv,m);g->n--;
}
static inline void b_group_wake(BWaitGroup *g,int all){
    if(!g->n)return;
    if(all)b_notify_all(&g->cv);else b_notify_one(&g->cv);
}
static inline void b_channel_changed(BChannel *q){
    if(q->observers){b_lock();b_group_wake(&b_observers,1);b_unlock();}
}
static inline void b_channel_drain(void){
    /* Joined workers cannot reference these objects. Destroy initialized
       native sync objects before the arena frees their containing blocks. */
    while(b_channels){
        BChannel *q=b_channels;b_channels=q->next;
        if(q->waits){
            b_notify_free(&q->waits->send.cv);b_notify_free(&q->waits->recv.cv);
            free(q->waits);
        }
        b_mutex_free(&q->mu);
    }
}
static inline BChannelWaits *b_channel_conditions(BChannel *q){
    if(!q->waits){
        BChannelWaits *w=calloc(1,sizeof(*w));
        if(!w || b_notify_init(&w->send.cv) || b_notify_init(&w->recv.cv))
            b_fail("channel condition initialization failed");
        q->waits=w;
    }
    return q->waits;
}
static inline int b_advance_slot(int slot,int cap){
#ifdef LF_STDLIB
    return lfcore_next_slot(slot,cap);
#else
    return slot+1>=cap?0:slot+1;
#endif
}
static inline int b_receive_state(BChannel *q,int cancelled){
#ifdef LF_STDLIB
    return lfcore_receive(q->count,q->closed,cancelled);
#else
    return q->count?1:(q->closed||cancelled?-1:0);
#endif
}
static inline BV b_channel(BV n){
    if(n.i<0)b_fail("negative channel capacity");
    BChannel *q=b_alloc(1,sizeof(*q));
    q->cap=n.i;q->buf=b_alloc(n.i?n.i:1,sizeof(BV));
    if(b_mutex_init(&q->mu))b_fail("channel mutex initialization failed");
    b_lock();q->next=b_channels;b_channels=q;b_unlock();
    return (BV){B_CHANNEL,0,.ptr=q};
}
static inline BV b_send_closed(BChannel *q){
    b_error=q->stage_error?q->stage_error:"send on closed channel";
    b_native_unlock(&q->mu);
    return bi(0);
}
static inline BV b_try_send(BV handle,BV value){
    BChannel *q=handle.ptr;b_native_lock(&q->mu);
    /* With zero capacity the slot is a pending offer, visible even to a poll.
       Wait for our own receipt, not for a possibly refilled slot to be empty. */
#ifdef LF_STDLIB
    int state;
    while((state=lfcore_send_state(q->count,q->cap,q->closed))==0)b_group_wait(&b_channel_conditions(q)->send,&q->mu);
    if(state<0)return b_send_closed(q);
#else
    while(!q->closed && q->count==(q->cap?q->cap:1))b_group_wait(&b_channel_conditions(q)->send,&q->mu);
    if(q->closed)return b_send_closed(q);
#endif
    uint64_t before=q->received;
    q->buf[q->write]=value;
    q->write=b_advance_slot(q->write,q->cap);
    q->count++;
    if(q->waits)b_group_wake(&q->waits->recv,0);
    b_channel_changed(q);
    if(!q->cap){
#ifdef LF_STDLIB
        while((state=lfcore_ack_state(q->received!=before,q->closed))==0)b_group_wait(&b_channel_conditions(q)->send,&q->mu);
        if(state<0)return b_send_closed(q);
#else
        while(q->received==before&&!q->closed)b_group_wait(&b_channel_conditions(q)->send,&q->mu);
        if(q->received==before)return b_send_closed(q);
#endif
    }
    b_native_unlock(&q->mu);return bi(0);
}
static inline BV b_send(BV handle,BV value){
    BV result=b_try_send(handle,value);
    if(b_error)b_fail(b_error);
    return result;
}
/* All receiving operations commit the handoff under the same lock. */
static inline BV b_take_locked(BChannel *q){
    BV value=q->buf[q->read];
    q->read=b_advance_slot(q->read,q->cap);
    q->count--;q->received++;
    /* Buffered: one slot became available. Rendezvous: the offer owner
       needs its ACK, and a different sender can post the next offer. */
    if(q->waits)b_group_wake(&q->waits->send,!q->cap);
    return value;
}
static inline BV b_recv_impl(BV handle,int zero_on_closed){
    BChannel *q=handle.ptr;b_native_lock(&q->mu);
    int state;
    while((state=b_receive_state(q,0))==0)b_group_wait(&b_channel_conditions(q)->recv,&q->mu);
    if(state<0){
        b_native_unlock(&q->mu);
        if(zero_on_closed)return bi(0);
        b_fail("receive from closed channel");
    }
    BV value=b_take_locked(q);
    b_native_unlock(&q->mu);return value;
}
static inline BV b_recv(BV handle){return b_recv_impl(handle,0);}
static inline BV b_recv_i32(BV handle){return b_recv_impl(handle,1);}
static inline BV b_close_with_error(BV handle,const char *cause){
    BChannel *q=handle.ptr;b_native_lock(&q->mu);q->closed=1;
    if(!q->stage_error)q->stage_error=cause;
    if(q->private_close)q->private_close(q);
#ifdef LF_STDLIB
    q->count=lfcore_close_count(q->count,q->cap);
#else
    if(!q->cap)q->count=0;
#endif
    if(q->waits){b_group_wake(&q->waits->send,1);b_group_wake(&q->waits->recv,1);}
    b_channel_changed(q);
    b_native_unlock(&q->mu);return bi(0);
}
static inline BV b_close(BV handle){return b_close_with_error(handle,NULL);}
static uint32_t b_sel_rr;
static inline int b_queue_order(const void *a,const void *b){
    uintptr_t x=(uintptr_t)*(BChannel *const *)a,y=(uintptr_t)*(BChannel *const *)b;
    return (x>y)-(x<y);
}
static inline void b_queue_set_lock(BChannel **qs,int k){
    for(int i=0;i<k;i++)b_native_lock(&qs[i]->mu);
}
static inline void b_queue_set_unlock(BChannel **qs,int k){
    while(k)b_native_unlock(&qs[--k]->mu);
}
static inline int b_select_case(BV *chs,int n,int blocking,BV *out){
    if(n<=0)return -1;
    /* Stack storage for ordinary selects; arbitrary larger sets still work.
       The original case order remains untouched for round-robin selection. */
    BChannel *local[8],**qs=local;
    if(n>8){
        if((size_t)n>SIZE_MAX/sizeof(*qs) || !(qs=malloc((size_t)n*sizeof(*qs))))
            b_fail("select lock set allocation failed");
    }
    for(int i=0;i<n;i++)qs[i]=chs[i].ptr;
    if(n>1)qsort(qs,(size_t)n,sizeof(*qs),b_queue_order);
    int k=1;
    for(int i=1;i<n;i++)if(qs[i]!=qs[k-1])qs[k++]=qs[i];
    b_queue_set_lock(qs,k);
    int picked=-1;
    for(;;){
        b_lock();uint32_t turn=b_sel_rr++;b_unlock();
        int open=0;
        for(int off=0;off<n;off++){
#ifdef LF_STDLIB
            int idx=(int)lfcore_select_index(turn,(uint32_t)off,(uint32_t)n);
#else
            int idx=(int)((turn%(uint32_t)n+(uint32_t)off)%(uint32_t)n);
#endif
            BChannel *q=chs[idx].ptr;
            int state=b_receive_state(q,0);
            if(state>0){
                *out=b_take_locked(q);
                picked=idx;
                break;
            }
            if(!state)open=1;
        }
        if(picked>=0||!blocking||!open)break;
        /* Holding the entire lock set makes scan+commit atomic. Before
           dropping it, take b_mu and register the failed scan. A notifier
           changing a watched queue must take b_mu, so it cannot signal
           between unlock and the atomic condition wait. */
        b_lock();
        for(int i=0;i<n;i++)((BChannel *)chs[i].ptr)->observers++;
        b_queue_set_unlock(qs,k);
        b_group_wait(&b_observers,&b_mu);
        b_unlock();
        b_queue_set_lock(qs,k);
        for(int i=0;i<n;i++)((BChannel *)chs[i].ptr)->observers--;
    }
    b_queue_set_unlock(qs,k);
    if(qs!=local)free(qs);
    return picked;
}
static inline BV b_select(BV arg){
    BV out=bi(0);
    int picked=arg.kind==B_ARRAY?b_select_case(arg.items,arg.len,0,&out):b_select_case(&arg,1,0,&out);
    return picked>=0?b_some(out):b_none();
}
typedef struct { int cancelled; } BCancel;
static inline BV b_cancel_token(void){return (BV){B_CANCEL,0,.ptr=b_alloc(1,sizeof(BCancel))};}
static inline BV b_cancel(BV tok){BCancel *c=tok.ptr;b_lock();c->cancelled=1;b_group_wake(&b_observers,1);b_unlock();return bi(0);}
static inline BV b_is_cancelled(BV tok){BCancel *c=tok.ptr;b_lock();int r=c->cancelled;b_unlock();return bb(r);}
static inline BV b_recv_cancel(BV handle,BV tok){
    BChannel *q=handle.ptr;BCancel *c=tok.ptr;
    b_native_lock(&q->mu);b_lock();
    int state;
    while((state=b_receive_state(q,c->cancelled))==0){
        q->observers++;
        b_native_unlock(&q->mu);
        b_group_wait(&b_observers,&b_mu);
        b_unlock();
        b_native_lock(&q->mu);b_lock();
        q->observers--;
    }
    b_unlock();
    if(state>0){
        BV value=b_take_locked(q);
        b_native_unlock(&q->mu);return b_some(value);
    }
    b_native_unlock(&q->mu);return b_none();
}
static inline BV b_atomic(BV v){BV r=b_group(B_MUT,1);r.items[0]=v;return r;}
static inline BV b_atomic_load(BV v){b_lock();BV x=v.items[0];b_unlock();return x;}
static inline BV b_atomic_store(BV v,BV x){b_lock();v.items[0]=x;b_unlock();return bi(0);}
static inline BV b_atomic_add(BV v,BV delta){
    b_lock();BV old=v.items[0];
    v.items[0]=bi((int32_t)((uint32_t)old.i+(uint32_t)delta.i));
    b_unlock();return old;
}
static inline BV b_mutex(BV v){BV r=b_group(B_MUT,2);r.items[0]=v;r.items[1]=bi(0);return r;}
static inline BV b_mutex_lock(BV v){b_lock();while(v.items[1].i)b_wait();v.items[1].i=1;b_unlock();return bi(0);}
static inline BV b_mutex_unlock(BV v){b_lock();v.items[1].i=0;b_wake();b_unlock();return bi(0);}
static inline BV b_mutex_get(BV v){return b_atomic_load(v);}
static inline BV b_mutex_set(BV v,BV x){return b_atomic_store(v,x);}
static inline BV b_text_split(BV src,BV sep){
    if(sep.len==0){
        BV arr=b_group(B_ARRAY,src.len);
        for(int i=0;i<src.len;i++){
            char *ch=b_alloc(2,1);ch[0]=src.s[i];arr.items[i]=(BV){B_TEXT,1,.s=ch};
        }
        return arr;
    }
    int cnt=1;
    const char *p=src.s,*hit;
    while((hit=strstr(p,sep.s))!=NULL){cnt++;p=hit+sep.len;}
    BV arr=b_group(B_ARRAY,cnt);
    int idx=0;p=src.s;
    while((hit=strstr(p,sep.s))!=NULL){
        int seg=(int)(hit-p);
        char *copy=b_alloc((size_t)seg+1,1);
        if(seg)memcpy(copy,p,(size_t)seg);
        arr.items[idx++]=(BV){B_TEXT,seg,.s=copy};
        p=hit+sep.len;
    }
    int tail=(int)strlen(p);
    char *tcopy=b_alloc((size_t)tail+1,1);
    if(tail)memcpy(tcopy,p,(size_t)tail);
    arr.items[idx]=(BV){B_TEXT,tail,.s=tcopy};
    return arr;
}
static inline BV b_text_replace(BV src,BV old_s,BV new_s){
    if(old_s.len==0)return b_text_slice(src,bi(0),bi(src.len));
    size_t cnt=0;const char *p=src.s,*hit;
    while((hit=strstr(p,old_s.s))!=NULL){cnt++;p=hit+old_s.len;}
    size_t out_len=(size_t)src.len+cnt*(size_t)new_s.len-cnt*(size_t)old_s.len;
    if(out_len>(size_t)INT_MAX)b_fail("long text");
    char *dst=b_alloc(out_len+1,1),*w=dst;
    p=src.s;
    while((hit=strstr(p,old_s.s))!=NULL){
        size_t chunk=(size_t)(hit-p);
        if(chunk){memcpy(w,p,chunk);w+=chunk;}
        if(new_s.len){memcpy(w,new_s.s,(size_t)new_s.len);w+=new_s.len;}
        p=hit+old_s.len;
    }
    size_t tail=strlen(p);
    if(tail)memcpy(w,p,tail);
    return (BV){B_TEXT,(int)out_len,.s=dst};
}
static inline BV b_text_join(BV parts,BV sep){
    size_t total=0;
    for(int i=0;i<parts.len;i++){
        if(i>0)total+=(size_t)sep.len;
        total+=(size_t)parts.items[i].len;
    }
    if(total>(size_t)INT_MAX)b_fail("long text");
    char *dst=b_alloc(total+1,1),*w=dst;
    for(int i=0;i<parts.len;i++){
        if(i>0&&sep.len){memcpy(w,sep.s,(size_t)sep.len);w+=sep.len;}
        int n=parts.items[i].len;
        if(n){memcpy(w,parts.items[i].s,(size_t)n);w+=n;}
    }
    return (BV){B_TEXT,(int)total,.s=dst};
}
static uint64_t b_t0;
static int b_t0_init;
static inline uint64_t b_mono_ms(void){
#ifdef _WIN32
    return (uint64_t)GetTickCount64();
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC,&ts);
    return (uint64_t)ts.tv_sec*1000u+(uint64_t)(ts.tv_nsec/1000000L);
#endif
}
static inline BV b_now_ms(void){
    b_lock();
    uint64_t now=b_mono_ms();
    if(!b_t0_init){b_t0=now;b_t0_init=1;}
    uint64_t diff=now-b_t0;
    b_unlock();
    return bi((int32_t)(uint32_t)diff);
}
static inline BV b_sleep_ms(BV ms){
    if(ms.i>0){
#ifdef _WIN32
        Sleep((DWORD)ms.i);
#else
        struct timespec ts;ts.tv_sec=ms.i/1000;ts.tv_nsec=(long)(ms.i%1000)*1000000L;
        nanosleep(&ts,NULL);
#endif
    }
    return bi(0);
}
#ifdef _WIN32
/* LanFlow Text is UTF-8 even when the process ANSI code page is not. */
static inline wchar_t *b_wide(const char *s){
    int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s,-1,NULL,0);
    if(!n)return NULL;
    wchar_t *out=b_alloc((size_t)n,sizeof *out);
    return MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s,-1,out,n)?out:NULL;
}
static inline BV b_utf8(const wchar_t *s){
    int n=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,s,-1,NULL,0,NULL,NULL);
    if(!n)b_fail("invalid UTF-16");
    char *out=b_alloc((size_t)n,1);
    if(!WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,s,-1,out,n,NULL,NULL))b_fail("invalid UTF-16");
    return (BV){B_TEXT,n-1,.s=out};
}
#endif
static inline BV b_env_get(BV name){
#ifdef _WIN32
    wchar_t *key=b_wide(name.s);
    if(!key)return b_none();
    DWORD size=GetEnvironmentVariableW(key,NULL,0);
    if(!size)return b_none();
    wchar_t *buf=b_alloc(size,sizeof *buf);
    SetLastError(ERROR_SUCCESS);
    DWORD n=GetEnvironmentVariableW(key,buf,size);
    if(n>=size||(!n&&GetLastError()!=ERROR_SUCCESS))return b_none();
    return b_some(b_utf8(buf));
#else
    const char *v=getenv(name.s);
    if(!v)return b_none();
    size_t n=strlen(v);
    if(n>(size_t)INT_MAX)b_fail("long text");
    char *copy=b_alloc(n+1,1);
    memcpy(copy,v,n);
    return b_some((BV){B_TEXT,(int)n,.s=copy});
#endif
}
#ifdef _WIN32
typedef struct { uint16_t sin_family, sin_port; uint32_t sin_addr; char sin_zero[8]; } BAddrIn;
typedef struct {
    int ready;
    int (__stdcall *wsa_startup)(uint16_t, void *);
    uintptr_t (__stdcall *fn_socket)(int, int, int);
    int (__stdcall *fn_setsockopt)(uintptr_t, int, int, const char *, int);
    int (__stdcall *fn_bind)(uintptr_t, const void *, int);
    int (__stdcall *fn_listen)(uintptr_t, int);
    int (__stdcall *fn_getsockname)(uintptr_t, void *, int *);
    uintptr_t (__stdcall *fn_accept)(uintptr_t, void *, int *);
    int (__stdcall *fn_connect)(uintptr_t, const void *, int);
    int (__stdcall *fn_recv)(uintptr_t, char *, int, int);
    int (__stdcall *fn_send)(uintptr_t, const char *, int, int);
    int (__stdcall *fn_close)(uintptr_t);
    int (__stdcall *fn_shutdown)(uintptr_t, int);
    int (__stdcall *fn_ioctl)(uintptr_t, long, u_long *);
    int (__stdcall *fn_select)(int, fd_set *, fd_set *, fd_set *, const struct timeval *);
    int (__stdcall *fn_error)(void);
    uint16_t (__stdcall *fn_htons)(uint16_t);
    uint16_t (__stdcall *fn_ntohs)(uint16_t);
    uint32_t (__stdcall *fn_inet_addr)(const char *);
} BNetApi;
static BNetApi b_net;
static inline int b_net_load(void){
    b_lock();
    if(!b_net.ready){
        HMODULE m=LoadLibraryA("ws2_32.dll");
        if(m){
            union { FARPROC p; void *v; } u;
            #define B_LOAD(field,sym) do{ u.p=GetProcAddress(m,sym); memcpy(&b_net.field,&u.v,sizeof(void*)); }while(0)
            B_LOAD(wsa_startup,"WSAStartup");B_LOAD(fn_socket,"socket");
            B_LOAD(fn_setsockopt,"setsockopt");B_LOAD(fn_bind,"bind");
            B_LOAD(fn_listen,"listen");B_LOAD(fn_getsockname,"getsockname");
            B_LOAD(fn_accept,"accept");B_LOAD(fn_connect,"connect");
            B_LOAD(fn_recv,"recv");B_LOAD(fn_send,"send");
            B_LOAD(fn_close,"closesocket");B_LOAD(fn_htons,"htons");
            B_LOAD(fn_shutdown,"shutdown");
            B_LOAD(fn_ioctl,"ioctlsocket");B_LOAD(fn_select,"select");
            B_LOAD(fn_error,"WSAGetLastError");
            B_LOAD(fn_ntohs,"ntohs");B_LOAD(fn_inet_addr,"inet_addr");
            #undef B_LOAD
            char wsa[512];
            if(b_net.wsa_startup&&b_net.fn_socket&&b_net.fn_close&&b_net.fn_shutdown&&
               b_net.fn_ioctl&&b_net.fn_select&&b_net.fn_error&&b_net.wsa_startup(0x0202,wsa)==0)b_net.ready=1;
        }
    }
    int ok=b_net.ready;
    b_unlock();
    return ok;
}
typedef uintptr_t BSocketFD;
static inline void b_native_close(BSocketFD fd){b_net.fn_close(fd);}
static inline void b_native_shutdown(BSocketFD fd){b_net.fn_shutdown(fd,2);}
#else
typedef int BSocketFD;
static inline void b_native_close(BSocketFD fd){close(fd);}
static inline void b_native_shutdown(BSocketFD fd){shutdown(fd,SHUT_RDWR);}
#endif

/* Language handles are never recycled. Closing removes the id immediately.
   In-flight calls retain the descriptor until their final release. */
typedef struct BSocket {
    struct BSocket *next;
    BSocketFD fd;
    int32_t id;
    size_t refs;
    int closing;
} BSocket;
static BSocket *b_socks;
static uint32_t b_next_sock=1;
static inline BV b_sock_register(BSocketFD fd){
#ifdef _WIN32
    /* shutdown alone does not interrupt an outstanding Winsock accept or
       receive. Keep the descriptor alive for its users but bound their wait. */
    u_long enabled=1;
    if(b_net.fn_ioctl(fd,FIONBIO,&enabled)) {
        b_native_close(fd);return b_err(bt("socket configuration failed"));
    }
#endif
    BSocket *entry=malloc(sizeof *entry);
    b_lock();
    if(!entry || b_next_sock>INT32_MAX){
        b_unlock();free(entry);b_native_close(fd);return b_err(bt("socket table full"));
    }
    int32_t id=(int32_t)b_next_sock++;
    *entry=(BSocket){b_socks,fd,id,1,0};
    b_socks=entry;
    b_unlock();
    return b_ok(bi(id));
}
static inline BSocket *b_sock_acquire(int32_t id){
    b_lock();
    BSocket *entry=b_socks;
    while(entry && entry->id!=id)entry=entry->next;
    if(entry)++entry->refs;
    b_unlock();return entry;
}
static inline void b_sock_release(BSocket *entry){
    b_lock();int last=--entry->refs==0;b_unlock();
    if(last){b_native_close(entry->fd);free(entry);}
}
static inline BV b_tcp_close(BV fd){
    b_lock();
    BSocket **link=&b_socks;
    while(*link && (*link)->id!=fd.i)link=&(*link)->next;
    BSocket *entry=*link;
    if(entry){entry->closing=1;*link=entry->next;}
    int active=entry && entry->refs>1;
    b_unlock();
    if(active)b_native_shutdown(entry->fd);
    if(entry)b_sock_release(entry);
    return bi(0);
}
static inline void b_sock_drain(void){
    while(b_socks)b_tcp_close(bi(b_socks->id));
}
#ifdef _WIN32
static inline int b_sock_retry(BSocket *s,int writing){
    if(b_net.fn_error()!=WSAEWOULDBLOCK)return 0;
    for(;;){
        b_lock();int stop=s->closing;b_unlock();
        if(stop)return 0;
        fd_set ready;
        ready.fd_count=1;ready.fd_array[0]=s->fd;
        struct timeval timeout={0,10000};
        int rc=b_net.fn_select(0,writing?NULL:&ready,writing?&ready:NULL,NULL,&timeout);
        if(rc<0)return 0;
        if(rc>0){
            b_lock();stop=s->closing;b_unlock();
            return !stop;
        }
    }
}
static inline uint32_t b_parse_ipv4(const char *host){
    if(!host||!host[0]||strcmp(host,"0.0.0.0")==0)return 0u;
    if(strcmp(host,"localhost")==0)host="127.0.0.1";
    return b_net.fn_inet_addr(host);
}
static inline BV b_tcp_listen(BV host,BV port){
    if(port.i<0||port.i>65535||!b_net_load())return b_err(bt("tcp_listen failed"));
    uintptr_t s=b_net.fn_socket(2,1,0);
    if(s==~(uintptr_t)0)return b_err(bt("tcp_listen failed"));
    int opt=1;
    if(b_net.fn_setsockopt(s,SOL_SOCKET,SO_EXCLUSIVEADDRUSE,(const char*)&opt,(int)sizeof(opt))){
        b_net.fn_close(s);return b_err(bt("tcp_listen failed"));
    }
    BAddrIn addr;memset(&addr,0,sizeof(addr));
    addr.sin_family=2;addr.sin_port=b_net.fn_htons((uint16_t)port.i);addr.sin_addr=b_parse_ipv4(host.s);
    if(addr.sin_addr==0xffffffffu&&strcmp(host.s,"255.255.255.255")!=0){b_net.fn_close(s);return b_err(bt("tcp_listen failed"));}
    if(b_net.fn_bind(s,&addr,(int)sizeof(addr))!=0||b_net.fn_listen(s,16)!=0){b_net.fn_close(s);return b_err(bt("tcp_listen failed"));}
    return b_sock_register(s);
}
static inline BV b_tcp_listener_port(BV fd){
    BSocket *s=b_sock_acquire(fd.i);if(!s)return bi(0);
    BAddrIn addr;int len=(int)sizeof(addr);memset(&addr,0,sizeof(addr));
    int rc=b_net.fn_getsockname(s->fd,&addr,&len);
    b_sock_release(s);
    if(rc!=0)return bi(0);
    return bi((int32_t)b_net.fn_ntohs(addr.sin_port));
}
static inline BV b_tcp_accept(BV fd){
    BSocket *s=b_sock_acquire(fd.i);if(!s)return b_err(bt("tcp_accept failed"));
    uintptr_t c;
    do { c=b_net.fn_accept(s->fd,NULL,NULL); }
    while(c==~(uintptr_t)0 && b_sock_retry(s,0));
    b_sock_release(s);
    if(c==~(uintptr_t)0)return b_err(bt("tcp_accept failed"));
    return b_sock_register(c);
}
static inline BV b_tcp_connect(BV host,BV port){
    if(port.i<0||port.i>65535||!b_net_load())return b_err(bt("tcp_connect failed"));
    uintptr_t s=b_net.fn_socket(2,1,0);
    if(s==~(uintptr_t)0)return b_err(bt("tcp_connect failed"));
    BAddrIn addr;memset(&addr,0,sizeof(addr));
    addr.sin_family=2;addr.sin_port=b_net.fn_htons((uint16_t)port.i);addr.sin_addr=b_parse_ipv4(host.s);
    if(addr.sin_addr==0xffffffffu||b_net.fn_connect(s,&addr,(int)sizeof(addr))!=0){b_net.fn_close(s);return b_err(bt("tcp_connect failed"));}
    return b_sock_register(s);
}
static inline BV b_tcp_read_bytes(BV fd,BV maxb){
    BSocket *s=maxb.i>0?b_sock_acquire(fd.i):NULL;if(!s)return b_err(bt("tcp_read_bytes failed"));
    char *buf=b_alloc((size_t)maxb.i+1,1);
    int n;
    do { n=b_net.fn_recv(s->fd,buf,maxb.i,0); } while(n<0 && b_sock_retry(s,0));
    b_sock_release(s);
    if(n<0)return b_err(bt("tcp_read_bytes failed"));
    return b_ok((BV){B_BYTES,n,.s=buf});
}
static inline BV b_tcp_write_bytes(BV fd,BV data){
    BSocket *s=b_sock_acquire(fd.i);if(!s)return b_err(bt("tcp_write_bytes failed"));
    int n;
    do { n=b_net.fn_send(s->fd,data.s,data.len,0); } while(n<0 && b_sock_retry(s,1));
    b_sock_release(s);
    if(n<0)return b_err(bt("tcp_write_bytes failed"));
    return b_ok(bi(n));
}
#else
static inline int b_parse_ipv4(const char *host,struct in_addr *out){
    if(!host||!host[0]||strcmp(host,"0.0.0.0")==0){out->s_addr=htonl(INADDR_ANY);return 1;}
    if(strcmp(host,"localhost")==0)host="127.0.0.1";
    return inet_pton(AF_INET,host,out)==1;
}
static inline BV b_tcp_listen(BV host,BV port){
    if(port.i<0||port.i>65535)return b_err(bt("tcp_listen failed"));
    int s=socket(AF_INET,SOCK_STREAM,0);
    if(s<0)return b_err(bt("tcp_listen failed"));
    int opt=1;setsockopt(s,SOL_SOCKET,SO_REUSEADDR,&opt,sizeof(opt));
    struct sockaddr_in addr;memset(&addr,0,sizeof(addr));
    addr.sin_family=AF_INET;addr.sin_port=htons((uint16_t)port.i);
    if(!b_parse_ipv4(host.s,&addr.sin_addr)||bind(s,(struct sockaddr*)&addr,sizeof(addr))!=0||listen(s,16)!=0){
        close(s);return b_err(bt("tcp_listen failed"));
    }
    return b_sock_register(s);
}
static inline BV b_tcp_listener_port(BV fd){
    struct sockaddr_in addr;socklen_t len=sizeof(addr);memset(&addr,0,sizeof(addr));
    BSocket *s=b_sock_acquire(fd.i);if(!s)return bi(0);
    int rc=getsockname(s->fd,(struct sockaddr*)&addr,&len);
    b_sock_release(s);
    if(rc!=0)return bi(0);
    return bi((int32_t)ntohs(addr.sin_port));
}
static inline BV b_tcp_accept(BV fd){
    BSocket *s=b_sock_acquire(fd.i);if(!s)return b_err(bt("tcp_accept failed"));
    int c=accept(s->fd,NULL,NULL);
    b_sock_release(s);
    return c<0?b_err(bt("tcp_accept failed")):b_sock_register(c);
}
static inline BV b_tcp_connect(BV host,BV port){
    if(port.i<0||port.i>65535)return b_err(bt("tcp_connect failed"));
    int s=socket(AF_INET,SOCK_STREAM,0);
    if(s<0)return b_err(bt("tcp_connect failed"));
    struct sockaddr_in addr;memset(&addr,0,sizeof(addr));
    addr.sin_family=AF_INET;addr.sin_port=htons((uint16_t)port.i);
    if(!b_parse_ipv4(host.s,&addr.sin_addr)||connect(s,(struct sockaddr*)&addr,sizeof(addr))!=0){
        close(s);return b_err(bt("tcp_connect failed"));
    }
    return b_sock_register(s);
}
static inline BV b_tcp_read_bytes(BV fd,BV maxb){
    BSocket *s=maxb.i>0?b_sock_acquire(fd.i):NULL;if(!s)return b_err(bt("tcp_read_bytes failed"));
    char *buf=b_alloc((size_t)maxb.i+1,1);
    ssize_t n=recv(s->fd,buf,(size_t)maxb.i,0);
    b_sock_release(s);
    if(n<0)return b_err(bt("tcp_read_bytes failed"));
    return b_ok((BV){B_BYTES,(int)n,.s=buf});
}
static inline BV b_tcp_write_bytes(BV fd,BV data){
    BSocket *s=b_sock_acquire(fd.i);if(!s)return b_err(bt("tcp_write_bytes failed"));
#ifdef MSG_NOSIGNAL
    ssize_t n=send(s->fd,data.s,(size_t)data.len,MSG_NOSIGNAL);
#else
    ssize_t n=send(s->fd,data.s,(size_t)data.len,0);
#endif
    b_sock_release(s);
    if(n<0)return b_err(bt("tcp_write_bytes failed"));
    return b_ok(bi((int32_t)n));
}
#endif
static inline BV b_tcp_write(BV fd,BV text){return b_tcp_write_bytes(fd,text);}
static inline const char *b_utf8_error(BV x){
    for(int i=0;i<x.len;){
        unsigned c=(unsigned char)x.s[i++];
        if(c<128){if(!c)return "NUL byte";continue;}
        int n=c>=194&&c<=223?1:c>=224&&c<=239?2:c>=240&&c<=244?3:0;
        if(!n||n>x.len-i)return "invalid UTF-8";
        unsigned first=(unsigned char)x.s[i];
        if((c==224&&first<160)||(c==237&&first>=160)||(c==240&&first<144)||(c==244&&first>=144))return "invalid UTF-8";
        while(n--)if(((unsigned char)x.s[i++]&192)!=128)return "invalid UTF-8";
    }
    return NULL;
}
static inline BV b_text_from_utf8(BV x){
    const char *error=b_utf8_error(x);
    if(error)return b_err(bt(error));
    return b_ok(b_text_slice(x,bi(0),bi(x.len)));
}
static inline BV b_tcp_read(BV fd,BV maxb){
    BV r=b_tcp_read_bytes(fd,maxb);
    if(r.kind!=B_OK)return b_err(bt("tcp_read failed"));
    BV dec=b_text_from_utf8(r.items[0]);
    return dec.kind==B_OK?dec:b_err(bt("tcp_read failed"));
}
typedef struct {uint32_t hash;BV key,val;} BSlot;
struct BD {uint32_t cap,count; BSlot *entries;};
static inline BV b_map(void){return (BV){B_MAP,0,.dict=b_alloc(1,sizeof(BD))};}
static inline uint32_t b_hash(BV key){
#ifdef LF_STDLIB
    if(key.kind==B_TEXT)return lfcore_key_text(&key);
    if(key.kind==B_UINT64)return lfcore_key_wide(key.u64);
    return lfcore_key_word((uint32_t)key.i);
#else
    uint32_t v=2166136261u;
    if(key.kind==B_TEXT){for(int i=0;i<key.len;i++)v=(v^(unsigned char)key.s[i])*16777619u;}
    else if(key.kind==B_UINT64){
        for(int i=0;i<64;i+=8)v=(v^(unsigned char)(key.u64>>i))*16777619u;
    }
    else v=(uint32_t)key.i*2654435761u;
    v^=v>>16;return v?v:1;
#endif
}
static inline BSlot *b_find(BD *d,BV key,uint32_t h){
    uint32_t i=h&(d->cap-1);
    while(d->entries[i].hash&&(d->entries[i].hash!=h||b_cmp(d->entries[i].key,key)))i=(i+1)&(d->cap-1);
    return d->entries+i;
}
#ifdef LF_DIRECT_PRIVATE_MAPS
static inline int b_private_map_grow(BD *d,uint32_t capacity);
#endif
static inline void b_put(BV obj,BV key,BV val){
    if(obj.kind==B_ARRAY){if(key.i<0||key.i>=obj.len)b_fail("array bound");obj.items[key.i]=val;return;}
    BD *d=obj.dict;
#ifdef LF_STDLIB
    uint32_t capacity=lfcore_map_capacity(d->count,d->cap);
    if(!capacity)b_fail("large map");
#else
    uint32_t capacity=d->cap;
    if(d->count>=capacity-capacity/4){
        if(capacity>=1u<<30)b_fail("large map");
        capacity=capacity?2*capacity:8;
    }
#endif
    if(capacity!=d->cap){
#ifdef LF_DIRECT_PRIVATE_MAPS
        if(capacity < 2048u || !b_private_map_grow(d,capacity))
#endif
        {
            uint32_t old=d->cap; BSlot *entries=d->entries;
            d->cap=capacity;d->entries=b_alloc(d->cap,sizeof(BSlot));
            for(uint32_t i=0;i<old;i++)if(entries[i].hash)*b_find(d,entries[i].key,entries[i].hash)=entries[i];
        }
    }
    uint32_t h=b_hash(key);BSlot *s=b_find(d,key,h);
    if(!s->hash)d->count++;
    *s=(BSlot){h,key,val};
}
static inline BV b_map_contains(BV obj,BV key){return bb(obj.dict->cap&&b_find(obj.dict,key,b_hash(key))->hash);}
static inline BV b_at(BV obj,BV key){
    if(obj.kind==B_ARRAY)return b_field(obj,key.i);
    if(!b_map_contains(obj,key).i)b_fail("missing key");
    return b_find(obj.dict,key,b_hash(key))->val;
}
/* A borrowed local has a stable arena cell, even across calls. Field projections
   retain the parent reference so updates rebuild the current record, not a stale
   snapshot. Indexed loans retain the container and key, never a hash slot. */
static inline BV b_cell(BV initial){
    BV r=b_group(B_MUT,1);
    r.items[0]=initial;
    return r;
}
static inline BV b_access(BV ref,int writable){
    if(ref.kind!=B_REF && ref.kind!=B_MUT)b_fail("expected reference");
    if(writable && ref.kind!=B_MUT)b_fail("immutable reference");
    if(!writable)ref.kind=B_REF;
    return ref;
}
static inline BV b_member_ref(BV parent,int field,int writable){
    BV r=b_group(writable?B_MUT:B_REF,2);
    r.items[0]=b_access(parent,writable);
    r.items[1]=bi(field);
    return r;
}
static inline BV b_index_ref(BV container,BV key,int writable){
    if(container.kind!=B_ARRAY && container.kind!=B_MAP)b_fail("expected container");
    (void)b_at(container,key);
    BV r=b_group(writable?B_MUT:B_REF,2);
    r.items[0]=container;
    r.items[1]=key;
    return r;
}
static inline BV b_load(BV ref){
    ref=b_access(ref,0);
    BV parent=ref.items[0];
    if(ref.len==1)return parent;
    BV key=ref.items[1];
    if(parent.kind==B_ARRAY||parent.kind==B_MAP)return b_at(parent,key);
    return b_field(b_load(parent),key.i);
}
static inline void b_store(BV ref,BV value){
    ref=b_access(ref,1);
    if(ref.len==1){ref.items[0]=value;return;}
    BV parent=ref.items[0],key=ref.items[1];
    if(parent.kind==B_ARRAY||parent.kind==B_MAP){b_put(parent,key,value);return;}
    b_store(parent,b_with(b_load(parent),key.i,value));
}
static inline BV b_map_get(BV obj,BV key){return b_map_contains(obj,key).i?b_some(b_at(obj,key)):b_none();}
static inline BV b_len(BV obj){return bi(obj.kind==B_MAP?(int)obj.dict->count:obj.len);}
static BV b_args;
static inline BV b_program_args(void){return b_args;}
static inline BV b_file_cap(void){return bi(0);}
static inline FILE *b_open_file(BV path,int writing){
#ifdef _WIN32
    wchar_t *wide=b_wide(path.s);
    return wide?_wfopen(wide,writing?L"wb":L"rb"):NULL;
#else
    return fopen(path.s,writing?"wb":"rb");
#endif
}
static inline BV b_read_file(BV cap,BV path){
    (void)cap;FILE *f=b_open_file(path,0);if(!f)return b_err(bt("open failed"));
    if(fseek(f,0,SEEK_END)){fclose(f);return b_err(bt("seek failed"));}
    long n=ftell(f);
    if(n<0||n>INT_MAX||fseek(f,0,SEEK_SET)){fclose(f);return b_err(bt("seek failed"));}
    char *s=b_alloc((size_t)n+1,1);size_t got=fread(s,1,(size_t)n,f);
    int bad=ferror(f);
    BV text=(BV){B_TEXT,(int)got,.s=s};
    if(fclose(f)||bad||got!=(size_t)n||b_utf8_error(text))return b_err(bt("read failed"));
    return b_ok(text);
}
static inline BV b_write_file(BV cap,BV path,BV value){
    (void)cap;FILE *f=b_open_file(path,1);if(!f)return b_err(bt("open failed"));
    size_t n=fwrite(value.s,1,value.len,f);int bad=fclose(f);
    return bad||n!=(size_t)value.len?b_err(bt("write failed")):b_ok(bi(0));
}
static inline void b_start(int argc,char **argv){
    if(atexit(b_finish))b_fail("cleanup failed");
#ifdef _WIN32
    (void)argv;
    LPWSTR *args=CommandLineToArgvW(GetCommandLineW(),&argc);
    if(!args||argc<1)b_fail("invalid command line");
    b_args=b_group(B_ARRAY,argc-1);
    for(int i=1;i<argc;i++)b_args.items[i-1]=b_utf8(args[i]);
    LocalFree(args);
#else
    b_args=b_group(B_ARRAY,argc-1);
    for(int i=1;i<argc;i++)b_args.items[i-1]=bt(argv[i]);
#endif
}
#endif
