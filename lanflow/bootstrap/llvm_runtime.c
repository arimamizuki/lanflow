/* Stable pointer ABI for the direct LLVM backend. Compiler logic lives in
   lanflow_front.lf. Values have the same invocation lifetime as lf_boot.h. */
#include "lf_boot.h"
static BV *box(BV value) {
    BV *p = b_alloc(1, sizeof *p);
    *p = value;
    return p;
}
void lf_start(int argc, char **argv) { b_start(argc, argv); }
BV *lf_int(int32_t x) { return box(bi(x)); }
BV *lf_bool(int32_t x) { return box(bb(x)); }
int32_t lf_scalar(BV *v) { return v->i; }
BV *lf_text(const char *s) { return box(bt(s)); }
BV *lf_concat(BV *a, BV *b) { return box(b_concat(*a,*b)); }
int32_t lf_compare(BV *a, BV *b) { return b_cmp(*a,*b); }
BV *lf_array(int32_t n) { return box(b_group(B_ARRAY,n)); }
BV *lf_record(int32_t n) { return box(b_group(B_RECORD,n)); }
void lf_init(BV *v,int32_t i,BV *x) {
    if(i<0 || i>=v->len) b_fail("invalid field");
    v->items[i] = *x;
}
BV *lf_field(BV *v,int32_t i) {
    if(i<0 || i>=v->len) b_fail("invalid field");
    return &v->items[i];
}
BV *lf_with(BV *v,int32_t i,BV *x) { return box(b_with(*v,i,*x)); }
BV *lf_map(void) { return box(b_map()); }
void lf_put(BV *v,BV *k,BV *x) { b_put(*v,*k,*x); }
BV *lf_at(BV *v,BV *k) { return box(b_at(*v,*k)); }
BV *lf_program_args(void) { return &b_args; }
BV *lf_file_cap(void) { return box(b_file_cap()); }
BV *lf_read_file(BV *cap,BV *path) { return box(b_read_file(*cap,*path)); }
BV *lf_unwrap(BV *x) { return box(b_must(*x)); }
BV *lf_is_ok(BV *x) { return box(b_is_ok(*x)); }
BV *lf_map_contains(BV *x,BV *k) { return box(b_map_contains(*x,*k)); }
BV *lf_len(BV *x) { return box(b_len(*x)); }
BV *lf_text_len(BV *x) { return box(b_text_len(*x)); }
BV *lf_text_byte_at(BV *x,BV *i) { return box(b_text_byte_at(*x,*i)); }
BV *lf_text_contains(BV *x,BV *part) { return box(b_text_contains(*x,*part)); }
BV *lf_text_slice(BV *x,BV *a,BV *b) { return box(b_text_slice(*x,*a,*b)); }
BV *lf_int_to_text(BV *x) { return box(b_int_to_text(*x)); }
BV *lf_bytes_from_text(BV *x) { return box(b_bytes_from_text(*x)); }
BV *lf_bytes_at(BV *x,BV *i) { return box(b_bytes_at(*x,*i)); }
BV *lf_bytes_len(BV *x) { return box(b_bytes_len(*x)); }
void lf_print(BV *x) { b_print(*x); }
