/* Linked as a separate C translation unit. Text arguments are read-only and
   borrowed for one call. Returned storage remains readable until copied. */
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

typedef struct { int32_t x, y; } Point;
typedef struct { uint8_t kind; uint16_t count; uint32_t id; } Frame;
typedef struct { uint8_t lo, hi; } Small;
typedef struct { uint8_t byte; } Single;
typedef struct { uint64_t value; } Wide;
typedef struct { uint16_t x, y; } TwoWords;
_Static_assert(sizeof(Point)==8 && offsetof(Point,y)==4, "point layout");
_Static_assert(sizeof(Frame)==8 && offsetof(Frame,count)==2 && offsetof(Frame,id)==4, "frame layout");
_Static_assert(sizeof(Single)==1 && sizeof(Small)==2 && sizeof(TwoWords)==4 && sizeof(Wide)==8, "widths");
Point bridge_point(Point a, Point b) { return (Point){a.y+b.x,a.x+b.y}; }
Frame bridge_frame(Frame f) {
    if (f.kind!=255 || f.count!=65535 || f.id!=UINT32_MAX) return (Frame){0};
    return (Frame){1,32769,UINT32_C(2147483648)};
}
Small bridge_small(Small s) { return (Small){s.hi,s.lo}; }
Single bridge_single(Single s) { return (Single){(uint8_t)(s.byte+1)}; }
Wide bridge_full(Wide s) { return (Wide){s.value+43}; }
TwoWords bridge_words(TwoWords s) { return (TwoWords){s.y,s.x}; }

/* Each borrowed input expands to data and length. Foreign results provide
   their length through the last parameter and remain owned by C. */
const uint8_t *bridge_buffer(int32_t which, int32_t *length) {
    static uint8_t data[24];
    if (which == -3) return data; /* caller must detect a missing length */
    if (which == -2) { *length = -7; return data; }
    if (which == -1) { *length = 4; return NULL; }
    if (!which) { *length = 0; return NULL; }
    *length = (int32_t)sizeof data;
    data[0] = 255; data[1] = 0; data[2] = 128; data[3] = 254;
    data[23] = (uint8_t)(which+6);
    return data;
}
int32_t bridge_check(int32_t prefix, const uint8_t *a, int32_t an, const uint8_t *b, int32_t bn) {
    if (!an && !bn) return prefix;
    if (an!=3 || bn!=2 || !a || !b) return -1;
    return a[0]==0 && a[1]==128 && a[2]==254 && b[0]==194 && b[1]==181 ? prefix+2 : -1;
}
const uint8_t *bridge_echo(const uint8_t *data, int32_t n, int32_t *length) {
    *length=n;
    return data;
}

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
