/* Include the implementation to test lost wakes and sequence rollover
   deterministically without exposing test hooks in the language ABI. */
#include "llvm_runtime.c"

static BV producer(BV f,BV unused){
    (void)unused;BV q=f.items[1];
    for(int i=1;i<=4096;i++)lf_send_i32_word(&q,i);
    lf_close(&q);return bi(0);
}
static BV waiting_send(BV f,BV unused){
    (void)unused;BV q=f.items[1];
    lf_try_send_i32_word(&q,91);
    int ok=b_error && !strcmp(b_error,"failed consumer");b_error=NULL;
    return bi(ok);
}
/* Closing before or after the single publication must result in either
   error/no visible element, or success/one drainable element; never both. */
static BV race_writer(BV f,BV unused){
    (void)unused;lf_try_send_i32_word(&f.items[1],37);
    int ok=!b_error;
    if(!ok && strcmp(b_error,"stop"))return bi(2);
    b_error=NULL;return bi(ok);
}
static BV waiting_recv(BV f,BV unused){
    (void)unused;return bi(lf_recv_i32_word(&f.items[1]));
}
static BV launch(BV (*fn)(BV,BV),BV q){
    BV f=b_closure(fn,1);f.items[1]=q;return b_launch(f);
}
static int parked(BChannel *q,int send){
    for(int i=0;i<5000;i++){
        LFSpsc *s=(LFSpsc*)q;
        int yes=atomic_load(send?&s->writer_waiting:&s->reader_waiting);
        if(yes)return 1;
        b_sleep_ms(bi(1));
    }
    return 0;
}
int main(void){
    BV zero=bi(0),fallback=*lf_channel_spsc_i32(&zero);
    if(((BChannel*)fallback.ptr)->private_close)return 1;
    for(int cap=1;cap<=7;cap+=3){
        BV n=bi(cap),q=*lf_channel_spsc_i32(&n);LFSpsc *s=q.ptr;
        if(!s->q.private_close)return 0; /* atomics not lock free here */
        /* Force a counter wrap, including non-power-of-two capacities. */
        atomic_store(&s->head,LF_SPSC_MASK-4);atomic_store(&s->tail,LF_SPSC_MASK-4);
        BV p=launch(producer,q);
        for(int i=1;i<=4096;i++)if(lf_recv_i32_word(&q)!=i)return 2;
        if(b_await(p).i || lf_recv_i32_word(&q)!=0)return 3;
        q=*lf_channel_spsc_i32(&n);
        for(int i=1;i<=cap;i++)lf_send_i32_word(&q,i);
        p=launch(waiting_send,q);
        if(!parked(q.ptr,1))return 4;
        b_close_with_error(q,"failed consumer");lf_close(&q);
        if(!b_await(p).i)return 5;
        for(int i=1;i<=cap;i++)if(lf_recv_i32_word(&q)!=i)return 6;
        if(lf_recv_i32_word(&q)!=0)return 7;
        q=*lf_channel_spsc_i32(&n);p=launch(waiting_recv,q);
        if(!parked(q.ptr,0))return 8;
        lf_close(&q);if(b_await(p).i)return 9;
    }
    /* Even if a consumer has seen a prefix and the producer still has
       unused capacity, failure close must prevent *all* later publications.
       Drain both the earlier prefix and the last commit before close. */
    {
        BV n=bi(7),q=*lf_channel_spsc_i32(&n);
        for(int i=1;i<=4;i++)lf_send_i32_word(&q,i);
        if(lf_recv_i32_word(&q)!=1)return 11;
        lf_send_i32_word(&q,5);
        b_close_with_error(q,"consumer stopped");
        lf_try_send_i32_word(&q,6);
        if(!b_error || strcmp(b_error,"consumer stopped"))return 12;
        b_error=NULL;
        for(int i=2;i<=5;i++)if(lf_recv_i32_word(&q)!=i)return 13;
        if(lf_recv_i32_word(&q)!=0)return 14;
    }
    for(int i=0;i<64;i++){
        BV n=bi(3),q=*lf_channel_spsc_i32(&n),p=launch(race_writer,q);
        b_close_with_error(q,"stop");lf_close(&q);
        int ok=b_await(p).i;
        if(ok>1 || lf_recv_i32_word(&q)!=(ok?37:0) || lf_recv_i32_word(&q)!=0)return 10;
    }
    b_status(bi(0));b_finish();
    puts("private typed edge: FIFO, wrap, close, failure cause, wake");return 0;
}
