"""Native-only IO adapters for the host LLVM emitter.

C returns an error pointer (NULL for success) and writes the payload through
an out parameter. The emitter constructs the actual LanFlow Result in SSA.
"""
from .native_stdlib import CLOCK_RAW_RUNTIME, NOW_RUNTIME, ENV_RUNTIME, NET_RUNTIME, native_headers


IO_DECLS = {
    "now_ms": "i32 @lf_llvm_now_ms()",
    "env_get": "ptr @lf_llvm_env_get(ptr)",
    "read_file": "ptr @lf_llvm_read_file(i32, ptr, ptr)",
    "write_file": "ptr @lf_llvm_write_file(i32, ptr, ptr)",
    "tcp_listen": "ptr @lf_llvm_tcp_listen(ptr, i32, ptr)",
    "tcp_connect": "ptr @lf_llvm_tcp_connect(ptr, i32, ptr)",
    "tcp_listener_port": "i32 @lf_llvm_tcp_listener_port(i32)",
    "tcp_accept": "ptr @lf_llvm_tcp_accept(i32, ptr)",
    "tcp_close": "void @lf_llvm_tcp_close(i32)",
    "tcp_read": "ptr @lf_llvm_tcp_read(i32, i32, ptr)",
    "tcp_write": "ptr @lf_llvm_tcp_write(i32, ptr, ptr)",
    "tcp_read_bytes": "ptr @lf_llvm_tcp_read_bytes(i32, i32, ptr, ptr)",
    "tcp_write_bytes": "ptr @lf_llvm_tcp_write_bytes(i32, ptr, i32, ptr)",
}


def emit_io(lines, name, dst, ty, args, tmp, scratch_slot):
    """Build aggregates in IR so the C ABI only sees pointers and scalars."""
    op = "@lf_llvm_" + name
    if name == "tcp_write_bytes":
        view = args[1][1]
        size, data = tmp(), tmp()
        lines.extend([
            f"  {size} = extractvalue %lf.bytes {view}, 0",
            f"  {data} = extractvalue %lf.bytes {view}, 1",
        ])
        args = [args[0], ("ptr", data), ("i32", size)]
    operands = ", ".join(f"{t} {v}" for t, v in args)
    if name in {"now_ms", "tcp_listener_port"}:
        lines.append(f"  {dst} = call i32 {op}({operands})")
        return
    if name == "tcp_close":
        lines.append(f"  call void {op}({operands})")
        return
    ret, ok, tag = tmp(), tmp(), tmp()
    if name == "env_get":
        lines.extend([
            f"  {ret} = call ptr {op}({operands})",
            f"  {ok} = icmp ne ptr {ret}, null",
            f"  {tag} = insertvalue {ty} zeroinitializer, i1 {ok}, 0",
            f"  {dst} = insertvalue {ty} {tag}, ptr {ret}, 1",
        ])
        return
    payload = {
        "write_file": (),
        "read_file": ("ptr",),
        "tcp_read": ("ptr",),
        "tcp_read_bytes": ("i32", "ptr"),
    }.get(name, ("i32",))
    slots = [scratch_slot(t) for t in payload]
    operands += "".join(f", ptr {slot}" for slot in slots)
    lines.extend([
        f"  {ret} = call ptr {op}({operands})",
        f"  {ok} = icmp eq ptr {ret}, null",
        f"  {tag} = insertvalue {ty} zeroinitializer, i1 {ok}, 0",
    ])
    if payload:
        values = [tmp() for _ in payload]
        for t, slot, value in zip(payload, slots, values):
            lines.append(f"  {value} = load {t}, ptr {slot}")
        item_ty, item = payload[0], values[0]
        if name == "tcp_read_bytes":
            head, item = tmp(), tmp()
            item_ty = "%lf.bytes"
            lines.extend([
                f"  {head} = insertvalue %lf.bytes zeroinitializer, i32 {values[0]}, 0",
                f"  {item} = insertvalue %lf.bytes {head}, ptr {values[1]}, 1",
            ])
        result = tmp()
        lines.append(f"  {result} = insertvalue {ty} {tag}, {item_ty} {item}, 1")
        tag = result
    lines.append(f"  {dst} = insertvalue {ty} {tag}, ptr {ret}, 2")


def with_io_runtime(ir: str, base: str) -> str:
    used = {name for name in IO_DECLS if f"@lf_llvm_{name}(" in ir}
    if "@lf_llvm_external_bytes(" in ir:
        used.add("external_bytes")
    if not used:
        return base
    net = any(name.startswith("tcp_") for name in used)
    sections = ["\n".join(native_headers(net, True, False, "env_get" in used)), base]
    if "now_ms" in used:
        sections += [CLOCK_RAW_RUNTIME, NOW_RUNTIME, "int32_t lf_llvm_now_ms(void) { return lf_now_ms(); }"]
    if net or used & {"read_file", "write_file", "env_get", "external_bytes"}:
        sections.append(OWNED)
    if "external_bytes" in used:
        sections.append(EXTERNAL_BYTES)
    if "env_get" in used:
        sections += [ENV_TYPES, ENV_RUNTIME, ENV_ADAPTER]
    if used & {"read_file", "write_file"}:
        sections.append(FILE_ADAPTERS)
    if net:
        network = NET_RUNTIME.replace("LF_NET_ENTER_BLOCK();", "((void)0);").replace(
            "LF_NET_EXIT_BLOCK();", "((void)0);")
        sections += [NET_TYPES, network, SOCKET_ADAPTERS]
    return "\n".join(sections)


OWNED = r'''
/* Strings and byte views may escape through aggregates or tasks. Keep the
   backing allocations alive until invocation teardown, including on errors. */
typedef struct LFIOBlock { void *data; struct LFIOBlock *next; } LFIOBlock;
static LFIOBlock *lf_io_blocks;
static atomic_flag lf_io_lock = ATOMIC_FLAG_INIT;
static void lf_io_cleanup(void) {
    while (lf_io_blocks) {
        LFIOBlock *item = lf_io_blocks;
        lf_io_blocks = item->next;
        free(item->data);
        free(item);
    }
}
static void lf_io_own(void *data) {
    if (!data) return;
    LFIOBlock *item = lf_alloc(sizeof *item);
    item->data = data;
    while (atomic_flag_test_and_set_explicit(&lf_io_lock, memory_order_acquire)) {}
    if (!lf_io_blocks && atexit(lf_io_cleanup)) abort();
    item->next = lf_io_blocks;
    lf_io_blocks = item;
    atomic_flag_clear_explicit(&lf_io_lock, memory_order_release);
}
'''

EXTERNAL_BYTES = r'''
void *lf_llvm_external_bytes(const unsigned char *src, int32_t n) {
    if (n < 0 || (n && !src)) { fputs("invalid Bytes from C\n", stderr); exit(70); }
    if (!n) return (void *)"";
    void *copy = lf_alloc((size_t)n);
    lf_io_own(copy);
    return memcpy(copy, src, (size_t)n);
}
'''

ENV_TYPES = r'''
typedef const char *LFOption_Text;
static inline LFOption_Text lf_some_Text(const char *s) { return s; }
static inline LFOption_Text lf_none_Text(void) { return NULL; }
'''
ENV_ADAPTER = r'''
const char *lf_llvm_env_get(const char *name) {
    const char *text = lf_env_get(name);
    lf_io_own((void *)text);
    return text;
}
'''

FILE_ADAPTERS = r'''
const char *lf_llvm_read_file(int32_t cap, const char *path, const char **out) {
    (void)cap;
    *out = NULL;
    FILE *f = fopen(path, "rb");
    if (!f) return "open failed";
    if (fseek(f, 0, SEEK_END)) { fclose(f); return "seek failed"; }
    long n = ftell(f);
    if (n < 0 || n > INT32_MAX || fseek(f, 0, SEEK_SET)) { fclose(f); return "seek failed"; }
    char *text = lf_alloc((size_t)n + 1);
    size_t count = fread(text, 1, (size_t)n, f);
    int failed = ferror(f);
    if (fclose(f) || failed || count != (size_t)n ||
        !lf_text_utf8_valid((const unsigned char *)text, count)) {
        free(text);
        return "read failed";
    }
    lf_io_own(text);
    *out = text;
    return NULL;
}
const char *lf_llvm_write_file(int32_t cap, const char *path, const char *text) {
    (void)cap;
    FILE *f = fopen(path, "wb");
    if (!f) return "open failed";
    size_t n = strlen(text);
    size_t count = fwrite(text, 1, n, f);
    return fclose(f) || count != n ? "write failed" : NULL;
}
'''

NET_TYPES = r'''
typedef struct { int32_t value; const char *err; } LFResult_Int32_Text;
typedef struct { const char *value; const char *err; } LFResult_Text_Text;
static inline LFResult_Int32_Text lf_ok_Int32_Text(int32_t v) { return (LFResult_Int32_Text){v,NULL}; }
static inline LFResult_Int32_Text lf_err_Int32_Text(const char *err) { return (LFResult_Int32_Text){0,err}; }
static inline LFResult_Text_Text lf_ok_Text_Text(const char *v) { return (LFResult_Text_Text){v,NULL}; }
static inline LFResult_Text_Text lf_err_Text_Text(const char *err) { return (LFResult_Text_Text){NULL,err}; }
'''
SOCKET_ADAPTERS = r'''
static const char *lf_io_int(LFResult_Int32_Text r, int32_t *out) {
    *out = r.value;
    return r.err;
}
const char *lf_llvm_tcp_listen(const char *host, int32_t port, int32_t *out) {
    return lf_io_int(lf_tcp_listen(host, port), out);
}
const char *lf_llvm_tcp_connect(const char *host, int32_t port, int32_t *out) {
    return lf_io_int(lf_tcp_connect(host, port), out);
}
int32_t lf_llvm_tcp_listener_port(int32_t id) { return lf_tcp_listener_port(id); }
void lf_llvm_tcp_close(int32_t id) { lf_tcp_close(id); }
const char *lf_llvm_tcp_accept(int32_t id, int32_t *out) {
    return lf_io_int(lf_tcp_accept(id, 0, NULL), out);
}
const char *lf_llvm_tcp_read(int32_t id, int32_t limit, const char **out) {
    LFResult_Text_Text r = lf_tcp_read(id, limit, 0, NULL);
    lf_io_own((void *)r.value);
    *out = r.value;
    return r.err;
}
const char *lf_llvm_tcp_write(int32_t id, const char *text, int32_t *out) {
    return lf_io_int(lf_tcp_write(id, text, 0, NULL), out);
}
const char *lf_llvm_tcp_read_bytes(int32_t id, int32_t limit, int32_t *length, void **out) {
    *length = 0;
    *out = NULL;
    lf_sock_t fd = lf_sock_get(id);
    if (fd == LF_BAD_SOCKET || limit <= 0) return "tcp_read_bytes failed";
    char *data = malloc((size_t)limit);
    if (!data) return "tcp_read_bytes failed";
    int count = lf_net_recv(fd, data, limit, 0, NULL);
    if (count < 0) { free(data); return "tcp_read_bytes failed"; }
    if (!count) { free(data); return NULL; }
    lf_io_own(data);
    *length = count;
    *out = data;
    return NULL;
}
const char *lf_llvm_tcp_write_bytes(int32_t id, const char *data, int32_t n, int32_t *out) {
    return lf_io_int(lf_net_send(id, data, (size_t)n, 0, NULL, "tcp_write_bytes failed"), out);
}
'''
