/* C11 runtime for the single-process bootstrap subset. All heap storage is
   owned by the invocation. Values share maps/arrays and immutable record data. */
#ifndef LF_BOOT_H
#define LF_BOOT_H
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
typedef HANDLE BThread;
static SRWLOCK b_mu=SRWLOCK_INIT;
static CONDITION_VARIABLE b_cv=CONDITION_VARIABLE_INIT;
static inline void b_lock(void){AcquireSRWLockExclusive(&b_mu);}
static inline void b_unlock(void){ReleaseSRWLockExclusive(&b_mu);}
static inline void b_wait(void){SleepConditionVariableSRW(&b_cv,&b_mu,INFINITE,0);}
static inline void b_wake(void){WakeAllConditionVariable(&b_cv);}
#else
#include <pthread.h>
typedef pthread_t BThread;
static pthread_mutex_t b_mu=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t b_cv=PTHREAD_COND_INITIALIZER;
static inline void b_lock(void){pthread_mutex_lock(&b_mu);}
static inline void b_unlock(void){pthread_mutex_unlock(&b_mu);}
static inline void b_wait(void){pthread_cond_wait(&b_cv,&b_mu);}
static inline void b_wake(void){pthread_cond_broadcast(&b_cv);}
#endif
typedef struct BBlock { struct BBlock *prev; size_t left; max_align_t align; unsigned char data[]; } BBlock;
static BBlock *b_blocks;
static _Thread_local BBlock *b_heap;
static inline void b_finish(void) {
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
        b_lock();p->prev=b_blocks;b_blocks=p;b_unlock();
        p->left=cap;b_heap=p;
    }
    b_heap->left-=n;
    return b_heap->data+b_heap->left;
}
typedef struct BV BV;
typedef struct BD BD;
struct BV { int kind, len; union { int32_t i; double f; BV (*fn)(BV,BV); void *ptr; const char *s; BV *items; BD *dict; }; };
enum { B_INT, B_BOOL, B_TEXT, B_BYTES, B_RECORD, B_ENUM, B_ARRAY, B_MAP, B_OK, B_ERR, B_REF, B_MUT, B_FLOAT, B_FN, B_TASK, B_CHANNEL };
static inline BV bi(int32_t i){return (BV){B_INT,0,.i=i};}
static inline BV bf(double x){return (BV){B_FLOAT,0,.f=x};}
static inline BV b_fdiv(BV x,BV y){
    if(y.f==0.0)b_fail("division by zero");
    return bf(x.f/y.f);
}
static inline BV bb(int i){return (BV){B_BOOL,0,.i=!!i};}
static inline BV bt(const char *s){size_t n=strlen(s);if(n>INT_MAX)b_fail("long text");return (BV){B_TEXT,(int)n,.s=s};}
static inline BV b_num(const char *s){return bi((int32_t)strtoul(s,NULL,s[0]=='0'&&(s[1]=='x'||s[1]=='X')?16:10));}
static inline BV b_text_len(BV x){return bi(x.len);}
static inline BV b_text_byte_at(BV x,BV i){return bi(i.i>=0&&i.i<x.len?(unsigned char)x.s[i.i]:-1);}
static inline BV b_text_contains(BV x,BV y){return bb(strstr(x.s,y.s)!=NULL);}
static inline BV b_text_slice(BV x,BV lo,BV hi){
    int a=lo.i<0?0:lo.i, z=hi.i>x.len?x.len:hi.i;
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
    int a=lo.i<0?0:lo.i,z=hi.i>x.len?x.len:hi.i;
    if(z<=a)return b_bytes_from_text(bt(""));
    return (BV){B_BYTES,z-a,.s=x.s+a};
}
static inline int b_cmp(BV x,BV y){
    if(x.kind!=y.kind)return x.kind-y.kind;
    if(x.kind==B_TEXT||x.kind==B_BYTES){
        if(x.len<0||y.len<0)b_fail("invalid byte length");
        size_t n=(unsigned)(x.len<y.len?x.len:y.len);
        int r=memcmp(x.s,y.s,n);
        return r?r:(x.len>y.len)-(x.len<y.len);
    }
    return (x.i>y.i)-(x.i<y.i);
}
static inline BV b_div(BV x,BV y,int rem){
    if(!y.i)b_fail("division by zero");
    return bi((int32_t)(rem?(int64_t)x.i%y.i:(int64_t)x.i/y.i));
}
static inline BV b_print(BV x){
    if(x.kind==B_TEXT)puts(x.s);
    else if(x.kind==B_FLOAT)printf("%g\n",x.f);
    else if(x.kind==B_BOOL)puts(x.i?"true":"false");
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
typedef struct BTask {
    BV closure,result;
    const char *error;
    BThread thread;
    int ready;
    struct BTask *next;
} BTask;
static BTask *b_tasks;
#ifdef _WIN32
static inline DWORD WINAPI b_worker(void *arg){
#else
static inline void *b_worker(void *arg){
#endif
    BTask *t=arg;
    BV value=b_invoke(t->closure,bi(0));
    b_lock();t->result=value;t->error=b_error;t->ready=1;b_wake();b_unlock();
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
    b_lock();t->next=b_tasks;b_tasks=t;b_unlock();
    return (BV){B_TASK,0,.ptr=t};
}
static inline BV b_await(BV f){
    if(f.kind!=B_TASK)b_fail("not a future");
    BTask *t=f.ptr;
    b_lock();while(!t->ready)b_wait();BV result=t->result;b_error=t->error;b_unlock();
    return result;
}
static inline int b_status(BV x){
    for(;;){
        b_lock();BTask *t=b_tasks;if(t)b_tasks=t->next;b_unlock();
        if(!t)break;
#ifdef _WIN32
        if(WaitForSingleObject(t->thread,INFINITE)!=WAIT_OBJECT_0)b_fail("join failed");
        CloseHandle(t->thread);
#else
        if(pthread_join(t->thread,NULL))b_fail("join failed");
#endif
    }
    if(b_error)b_fail(b_error);
    return x.i;
}
typedef struct { BV *buf; int cap,read,write,count,closed,waiting; } BChannel;
static inline BV b_channel(BV n){
    if(n.i<0)b_fail("negative channel capacity");
    BChannel *q=b_alloc(1,sizeof(*q));
    q->cap=n.i;q->buf=b_alloc(n.i?n.i:1,sizeof(BV));
    return (BV){B_CHANNEL,0,.ptr=q};
}
static inline BV b_send(BV handle,BV value){
    BChannel *q=handle.ptr;b_lock();
    while(!q->closed && (q->cap?q->count==q->cap:q->count||!q->waiting))b_wait();
    if(q->closed)b_fail("send to closed channel");
    q->buf[q->write]=value;
    if(++q->write>=q->cap)q->write=0;
    q->count++;b_wake();
    while(!q->cap&&q->count)b_wait();
    b_unlock();return bi(0);
}
static inline BV b_recv(BV handle){
    BChannel *q=handle.ptr;b_lock();q->waiting++;b_wake();
    while(!q->count&&!q->closed)b_wait();
    q->waiting--;
    if(!q->count)b_fail("receive from closed channel");
    BV value=q->buf[q->read];
    if(++q->read>=q->cap)q->read=0;
    q->count--;b_wake();b_unlock();return value;
}
static inline BV b_close(BV handle){
    BChannel *q=handle.ptr;b_lock();q->closed=1;b_wake();b_unlock();return bi(0);
}
static inline BV b_text_from_utf8(BV x){
    for(int i=0;i<x.len;){
        unsigned c=(unsigned char)x.s[i++];
        if(c<128){if(!c)return b_err(bt("NUL byte"));continue;}
        int n=c>=194&&c<=223?1:c>=224&&c<=239?2:c>=240&&c<=244?3:0;
        if(!n||n>x.len-i)return b_err(bt("invalid UTF-8"));
        unsigned first=(unsigned char)x.s[i];
        if((c==224&&first<160)||(c==237&&first>=160)||(c==240&&first<144)||(c==244&&first>=144))return b_err(bt("invalid UTF-8"));
        while(n--)if(((unsigned char)x.s[i++]&192)!=128)return b_err(bt("invalid UTF-8"));
    }
    return b_ok(b_text_slice(x,bi(0),bi(x.len)));
}
typedef struct {uint32_t hash;BV key,val;} BSlot;
struct BD {uint32_t cap,count; BSlot *entries;};
static inline BV b_map(void){return (BV){B_MAP,0,.dict=b_alloc(1,sizeof(BD))};}
static inline uint32_t b_hash(BV key){
    uint32_t v=2166136261u;
    if(key.kind==B_TEXT){for(int i=0;i<key.len;i++)v=(v^(unsigned char)key.s[i])*16777619u;}
    else v=(uint32_t)key.i*2654435761u;
    v^=v>>16;return v?v:1;
}
static inline BSlot *b_find(BD *d,BV key,uint32_t h){
    uint32_t i=h&(d->cap-1);
    while(d->entries[i].hash&&(d->entries[i].hash!=h||b_cmp(d->entries[i].key,key)))i=(i+1)&(d->cap-1);
    return d->entries+i;
}
static inline void b_put(BV obj,BV key,BV val){
    if(obj.kind==B_ARRAY){if(key.i<0||key.i>=obj.len)b_fail("array bound");obj.items[key.i]=val;return;}
    BD *d=obj.dict;
    if(d->count>=d->cap-d->cap/4){
        uint32_t old=d->cap; BSlot *entries=d->entries;
        if(old>=1u<<30)b_fail("large map");
        d->cap=old?2*old:8;d->entries=b_alloc(d->cap,sizeof(BSlot));
        for(uint32_t i=0;i<old;i++)if(entries[i].hash)*b_find(d,entries[i].key,entries[i].hash)=entries[i];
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
static inline BV b_read_file(BV cap,BV path){
    (void)cap;FILE *f=fopen(path.s,"rb");if(!f)return b_err(bt("open failed"));
    if(fseek(f,0,SEEK_END)){fclose(f);return b_err(bt("seek failed"));}
    long n=ftell(f);
    if(n<0||n>INT_MAX||fseek(f,0,SEEK_SET)){fclose(f);return b_err(bt("seek failed"));}
    char *s=b_alloc((size_t)n+1,1);size_t got=fread(s,1,(size_t)n,f);
    int bad=ferror(f);fclose(f);
    if(bad||got!=(size_t)n||memchr(s,0,got))return b_err(bt("read failed"));
    return b_ok(bt(s));
}
static inline BV b_write_file(BV cap,BV path,BV value){
    (void)cap;FILE *f=fopen(path.s,"wb");if(!f)return b_err(bt("open failed"));
    size_t n=fwrite(value.s,1,value.len,f);int bad=fclose(f);
    return bad||n!=(size_t)value.len?b_err(bt("write failed")):b_ok(bi(0));
}
static inline void b_start(int argc,char **argv){
    if(atexit(b_finish))b_fail("cleanup failed");
    b_args=b_group(B_ARRAY,argc-1);
    for(int i=1;i<argc;i++)b_args.items[i-1]=bt(argv[i]);
}
#endif
