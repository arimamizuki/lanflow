/* Linked as a separate C translation unit. Text arguments are read-only and
   borrowed for one call. Returned storage remains readable until copied. */
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

_Static_assert(sizeof(int32_t)==4 && sizeof(uint64_t)==8 && sizeof(double)==8, "scalar ABI");
_Static_assert(sizeof(bool)==1 && sizeof(uint16_t)==2, "narrow scalar ABI");

static int32_t written;
void bridge_store(int32_t x) { written = x; }
int32_t bridge_load(void) { return written; }
bool bridge_test(bool value, uint8_t byte, uint16_t word, uint32_t wide, uint64_t high) {
    return !value && byte == UINT8_MAX && word == UINT16_MAX &&
           wide == UINT32_MAX && high == UINT64_MAX;
}
uint8_t bridge_byte(uint8_t x) { return (uint8_t)(x + 1); }
uint16_t bridge_word(uint16_t x) { return (uint16_t)(x + 1); }
uint32_t bridge_wide(uint32_t x) { return x + 1; }
uint64_t bridge_high(uint64_t x) { return x + 1; }
double bridge_scale(double x, int32_t n) { return x * n; }
int32_t bridge_bytes(const char *text, int32_t length) {
    if (length < 0 || strlen(text) != (size_t)length) return -1;
    return length ? (unsigned char)text[length - 1] : 0;
}
const char *bridge_text(int32_t which) {
    static char storage[16];
    if (which < 0) return NULL;
    if (which == 2) return "\xc0\x80";
    strcpy(storage, which ? "next" : "copy");
    return storage;
}
