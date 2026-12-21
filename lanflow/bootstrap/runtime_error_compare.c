/* Independent seed reference and the direct runtime have separate TLS slots. */
#include "lf_boot.h"
#include <limits.h>

extern void lf_start(int, char **);
extern void lf_finish(void);
extern BV *lf_try_unwrap_result(BV *);
extern BV *lf_catch(void);
extern int32_t lf_pending(void);

static int count;
static void compare(BV payload) {
    BV input = b_err(payload);
    b_error = NULL;
    BV expected = b_unwrap_result(input);
    BV *actual = lf_try_unwrap_result(&input);
    if (!b_error || !lf_pending() || !actual || b_cmp(expected,*actual)) exit(1);
    BV *message = lf_catch();
    if (lf_pending() || !message || message->kind != B_TEXT || strcmp(b_error,message->s)) {
        fprintf(stderr,"error payload %d at %d\n",payload.kind,count);
        exit(2);
    }
    b_error = NULL;
    BV value = b_ok(payload);
    actual = lf_try_unwrap_result(&value);
    if (!actual || lf_pending() || b_cmp(payload,*actual)) exit(3);
    count++;
}

int main(int argc,char **argv) {
    lf_start(argc,argv);
    compare(bi(INT32_MIN)); compare(bi(INT32_MAX)); compare(bi(0));
    compare(bu(UINT32_MAX)); compare(bu64(UINT64_MAX)); compare(bu64(0));
    compare(bb(0)); compare(bb(1)); compare(bt("")); compare(bt("\xc3\xa9\xe4\xb8\x96"));
    compare(bf(0.125));
    uint64_t n=37;
    for (int i=0;i<1024;i++) {
        n=n*UINT64_C(6364136223846793005)+UINT64_C(1);
        compare(bi((int32_t)n)); compare(bu((uint32_t)n)); compare(bu64(n));
    }
    printf("errors=%d values=%d\n",count,count);
    lf_finish();
    b_finish();
    return 0;
}
