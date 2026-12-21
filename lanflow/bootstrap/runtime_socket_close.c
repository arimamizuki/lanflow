/* Check a real wait before closing. The parent test process enforces a timeout. */
#include "lf_boot.h"

static BV blocking(BV capture, BV argument) {
    (void)argument;
    BV handle=capture.items[1];
    if (!capture.items[2].i) return b_tcp_accept(handle);
    return b_tcp_read_bytes(handle,bi(1));
}

static int await_blocked(int id) {
    for (int i=0;i<1000;i++) {
        b_lock();
        BSocket *s=b_socks;
        while (s && s->id!=id) s=s->next;
        int busy=s && s->refs>1;
        b_unlock();
        if (busy) return 1;
        b_sleep_ms(bi(1));
    }
    return 0;
}

static int cycle(int reading) {
    BV loopback=bt("127.0.0.1");
    BV server=b_must(b_tcp_listen(loopback,bi(0)));
    BV peer=bi(0), handle=server;
    if (reading) {
        peer=b_must(b_tcp_connect(loopback,b_tcp_listener_port(server)));
        handle=b_must(b_tcp_accept(server));
    }
    BV fn=b_closure(blocking,2);
    fn.items[1]=handle;
    fn.items[2]=bi(reading);
    BV job=b_launch(fn);
    if (!await_blocked(handle.i)) return 1;
    b_sleep_ms(bi(2));
    b_tcp_close(handle);
    b_tcp_close(handle);
    if (b_sock_acquire(handle.i)) return 2;
    BV result=b_await(job);
    if (!reading && result.kind!=B_ERR) return 3;
    if (reading && result.kind!=B_ERR && (result.kind!=B_OK || result.items[0].len!=0)) return 4;
    if (reading) { b_tcp_close(peer); b_tcp_close(server); }
    if (b_socks || b_tasks) return 5;
    return 0;
}

int main(int argc, char **argv) {
    b_start(argc,argv);
    for (int mode=0; mode<2; mode++) {
        for (int i=0;i<32;i++) {
            int result=cycle(mode==0);
            if (result) return result;
        }
        printf("%s=32\n",mode==0?"read":"accept");
        fflush(stdout);
    }
    return b_status(bi(0));
}
