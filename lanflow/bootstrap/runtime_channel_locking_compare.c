/* All checks are semantic (no performance threshold). A process timeout in
   selfhost.cmake catches a lost notification or reversed lock order. */
#include "lf_boot.h"
#include <stdatomic.h>

enum { ITEMS=128, TOTAL=2*ITEMS };
static _Atomic int seen[TOTAL],bad,finished;
static void record(BV v){
    if(v.i<1 || v.i>TOTAL){atomic_store(&bad,1);return;}
    if(atomic_fetch_add(&seen[v.i-1],1))atomic_store(&bad,1);
}
static BV producer(BV f,BV ignored){
    (void)ignored;
    for(int i=1;i<=ITEMS;i++)b_send(f.items[1],bi(i+f.items[2].i));
    b_close(f.items[1]);return bi(0);
}
static BV half_producer(BV f,BV ignored){
    (void)ignored;
    for(int i=1;i<=ITEMS/2;i++)b_send(f.items[1],bi(i+f.items[2].i));
    return bi(0);
}
static BV plain(BV f,BV ignored){
    (void)ignored;
    BV v;
    while((v=b_recv_i32(f.items[1])).i)record(v);
    return bi(0);
}
static BV selector(BV f,BV ignored){
    (void)ignored;
    BV ch[10],v;
    for(int i=0;i<10;i++)ch[i]=f.items[1+(i%2)];
    while(b_select_case(ch,10,1,&v)>=0)record(v);
    return bi(0);
}
static BV launch2(BV (*fn)(BV,BV),BV a,BV b){
    BV f=b_closure(fn,2);f.items[1]=a;f.items[2]=b;return b_launch(f);
}
static BV independent(BV f,BV ignored){
    (void)ignored;b_send(f.items[1],bi(17));atomic_store(&finished,1);return bi(0);
}
int main(void){
    BV a=b_channel(bi(1)),b=b_channel(bi(1));
    /* Holding a's mutex cannot block plain send on b, even from a worker. */
    b_native_lock(&((BChannel*)a.ptr)->mu);
    BV t=launch2(independent,b,bi(0));
    for(int i=0;i<5000 && !atomic_load(&finished);i++)b_sleep_ms(bi(1));
    int independent_done=atomic_load(&finished);
    b_native_unlock(&((BChannel*)a.ptr)->mu);
    if(!independent_done || b_await(t).i || b_recv(b).i!=17)return 1;
    b_status(bi(0));b_finish();
    for(int cycle=0;cycle<12;cycle++){
        for(int i=0;i<TOTAL;i++)atomic_store(&seen[i],0);
        a=b_channel(bi(cycle%3));b=b_channel(bi((cycle+1)%3));
        /* Opposite order + duplicates exercise canonicalization. Plain
           consumers race each selector for the same offers during close. */
        BV tasks[8];
        tasks[0]=launch2(selector,a,b);tasks[1]=launch2(selector,b,a);
        tasks[2]=launch2(plain,a,bi(0));tasks[3]=launch2(plain,b,bi(0));
        if(cycle<6){
            tasks[4]=launch2(producer,a,bi(0));tasks[5]=launch2(producer,b,bi(ITEMS));
            for(int i=4;i<6;i++)if(b_await(tasks[i]).i)return 2;
        }else{
            for(int i=0;i<4;i++)
                tasks[4+i]=launch2(half_producer,i<2?a:b,bi(i*(ITEMS/2)));
            for(int i=4;i<8;i++)if(b_await(tasks[i]).i)return 2;
            b_close(a);b_close(b);
        }
        for(int i=0;i<4;i++)if(b_await(tasks[i]).i)return 2;
        for(int i=0;i<TOTAL;i++)if(atomic_load(&seen[i])!=1)return 3;
        if(atomic_load(&bad) || ((BChannel*)a.ptr)->observers ||
           ((BChannel*)b.ptr)->observers || b_observers.n)return 4;
        b_status(bi(0));b_finish();
        if(b_channels || b_blocks)return 5;
    }
    puts("channel locking: independent queues, exact-once overlapping select");return 0;
}
