/* Deterministic close/wakeup probes: wait for actual registrations (not an
   assumed scheduling delay) before changing a predicate. Can also be built
   standalone, without LF_STDLIB, to exercise the seed reference path. */
#include "lf_boot.h"

static BV writer(BV env,BV ignored) {
    (void)ignored;
    b_try_send(env.items[1],bi(19));
    int propagated=b_error && !strcmp(b_error,"failed stage");
    b_error=NULL;
    return bi(propagated);
}
static BV reader(BV env,BV ignored) {
    (void)ignored;
    return b_recv_i32(env.items[1]);
}
static BV cancellable(BV env,BV ignored) {
    (void)ignored;
    return bi(b_recv_cancel(env.items[1],env.items[2]).kind == B_ERR);
}
static BV select2(BV env,BV ignored) {
    (void)ignored;
    BV qs[]={env.items[1],env.items[1],env.items[2]}, out=bi(0);
    int selected=b_select_case(qs,3,1,&out);
    return bi(selected<0?-1:out.i);
}
static BV launch1(BV (*fn)(BV,BV),BV q){
    BV f=b_closure(fn,1);f.items[1]=q;return b_launch(f);
}
static int registered(BV h,unsigned writers,unsigned readers,unsigned observers) {
    BChannel *q=h.ptr;
    for(int i=0;i<5000;i++){
        b_native_lock(&q->mu);b_lock();
        int yes=(q->waits?q->waits->send.n:0)==writers &&
                (q->waits?q->waits->recv.n:0)==readers && b_observers.n==observers;
        b_unlock();b_native_unlock(&q->mu);
        if(yes)return 1;
        b_sleep_ms(bi(1));
    }
    return 0;
}

int main(void) {
    for(int cap=0;cap<=1;cap++){
        BV q=b_channel(bi(cap)), tasks[3];
        if(cap)b_send(q,bi(91));
        for(int i=0;i<3;i++)tasks[i]=launch1(writer,q);
        if(!registered(q,3,0,0))return 1;
        /* cap=0: one sender awaits its own ACK, two await a free slot.
           cap=1: all three await space. Close must release every waiter. */
        b_close_with_error(q,"failed stage");b_close(q);
        for(int i=0;i<3;i++)if(b_await(tasks[i]).i!=1)return 2;
        if(cap && b_recv_i32(q).i!=91)return 3;
        if(b_recv_i32(q).i!=0)return 4;

        BV r=b_channel(bi(cap)), token=b_cancel_token();
        for(int i=0;i<3;i++)tasks[i]=launch1(reader,r);
        BV f=b_closure(cancellable,2);f.items[1]=r;f.items[2]=token;
        BV c=b_launch(f);
        if(!registered(r,0,3,1))return 5;
        b_cancel(token);
        if(b_await(c).i!=1 || !registered(r,0,3,0))return 6;
        b_close(r);
        for(int i=0;i<3;i++)if(b_await(tasks[i]).i!=0)return 7;
        b_status(bi(0));b_finish();
        if(b_channels || b_blocks || b_observers.n)return 8;
    }
    /* Selecting the same channel twice and another channel once must
       register all dependencies, then remove them before returning. */
    for(int closeOnly=0;closeOnly<2;closeOnly++){
        BV one=b_channel(bi(1)), two=b_channel(bi(1));
        BV f=b_closure(select2,2);f.items[1]=one;f.items[2]=two;
        BV task=b_launch(f);
        if(!registered(one,0,0,1))return 9;
        BChannel *qs[]={one.ptr,two.ptr};qsort(qs,2,sizeof(*qs),b_queue_order);
        b_queue_set_lock(qs,2);
        int valid=((BChannel *)one.ptr)->observers==2 && ((BChannel *)two.ptr)->observers==1;
        b_queue_set_unlock(qs,2);
        if(!valid)return 10;
        b_close(one);
        if(!closeOnly)b_send(two,bi(53));
        b_close(two);
        if(b_await(task).i!=(closeOnly?-1:53))return 11;
        if(((BChannel *)one.ptr)->observers || ((BChannel *)two.ptr)->observers)return 12;
        b_status(bi(0));b_finish();
    }
    puts("channel wait groups: closed and drained");return 0;
}
