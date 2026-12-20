"""On-demand C11 clock, environment, socket, and reactor support."""

SUSPENDING_TCP = frozenset({"tcp_accept", "tcp_read", "tcp_write", "tcp_read_bytes", "tcp_write_bytes"})
BYTES_BUILTINS = frozenset({"bytes_from_text", "bytes_slice", "bytes_len", "bytes_at", "text_from_utf8"})
NATIVE_BUILTINS = BYTES_BUILTINS | SUSPENDING_TCP | frozenset({
    "now_ms", "sleep_ms", "env_get", "tcp_listen", "tcp_listener_port",
    "tcp_connect", "tcp_close",
})


def native_headers(uses_net: bool, uses_clock: bool, uses_concurrency: bool, uses_env: bool) -> list[str]:
    if not (uses_net or uses_clock or uses_env):
        return []
    lines = [
        "#ifdef _WIN32", "#ifndef _WIN32_WINNT", "#define _WIN32_WINNT 0x0600", "#endif",
        "#ifndef WIN32_LEAN_AND_MEAN", "#define WIN32_LEAN_AND_MEAN", "#endif",
    ]
    if uses_net:
        lines += ["#include <winsock2.h>", "#include <ws2tcpip.h>"]
    if not uses_concurrency:
        lines += ["#include <windows.h>"]
    lines += ["#else", "#ifndef _POSIX_C_SOURCE", "#define _POSIX_C_SOURCE 200809L", "#endif"]
    if uses_clock:
        lines += ["#include <time.h>", "#include <errno.h>"]
    if uses_net:
        lines += [
            "#include <sys/types.h>", "#include <sys/socket.h>", "#include <netinet/in.h>",
            "#include <arpa/inet.h>", "#include <netdb.h>", "#include <fcntl.h>",
            "#include <unistd.h>", "#include <poll.h>",
        ]
    lines += ["#endif"]
    if uses_net or uses_clock:
        lines += ["#include <stdatomic.h>"]
    return lines


def native_runtime(builtins: set[str], uses_concurrency: bool, uses_reactor: bool) -> list[str]:
    if not builtins:
        return []
    sections = []
    if "now_ms" in builtins or uses_reactor:
        sections.append(CLOCK_RAW_RUNTIME)
    if "now_ms" in builtins:
        sections.append(NOW_RUNTIME)
    if "sleep_ms" in builtins:
        sections.append(SLEEP_RUNTIME)
    if "env_get" in builtins:
        sections.append(ENV_RUNTIME)
    uses_net = any(name.startswith("tcp_") for name in builtins)
    if "text_from_utf8" in builtins or uses_net:
        sections.append(UTF8_RUNTIME)
    if "text_from_utf8" in builtins:
        sections.append(DECODE_RUNTIME)
    if uses_net:
        if uses_reactor:
            sections.append("#define LF_REACTOR_NET 1\nstatic void lf_reactor_closed(int32_t id);")
        sections.append(NET_RUNTIME.replace("LF_NET_ENTER_BLOCK();", "_lf_rt_enter_block();" if uses_concurrency else "((void)0);")
                        .replace("LF_NET_EXIT_BLOCK();", "_lf_rt_exit_block();" if uses_concurrency else "((void)0);"))
    if builtins & {"tcp_read_bytes", "tcp_write_bytes"}:
        sections.append(NET_BYTES_RUNTIME)
    if uses_reactor:
        if "tcp_connect" in builtins:
            sections.append(CONNECT_RUNTIME)
        if not uses_net:
            sections.append(TIMER_ONLY_POLL)
        sections.append(REACTOR_RUNTIME)
    return "\n\n".join(sections).splitlines() + [""]


CLOCK_RAW_RUNTIME = r'''
static inline uint64_t lf_clock_raw_ms(void) {
#ifdef _WIN32
    return (uint64_t)GetTickCount64();
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
#endif
}
'''

NOW_RUNTIME = r'''
static atomic_uint_fast64_t _lf_clock_origin = 0;
static inline void lf_clock_start(void) {
    uint64_t expected = 0;
    uint64_t current = lf_clock_raw_ms();
    (void)atomic_compare_exchange_strong_explicit(&_lf_clock_origin, &expected, current, memory_order_acq_rel, memory_order_acquire);
}
static int32_t lf_now_ms(void) {
    lf_clock_start();
    uint64_t origin = atomic_load_explicit(&_lf_clock_origin, memory_order_acquire);
    uint64_t current = lf_clock_raw_ms();
    return (int32_t)(uint32_t)(current - origin);
}
'''

SLEEP_RUNTIME = r'''
static inline void lf_sleep_ms(int32_t ms) {
    if (ms <= 0) return;
#ifdef _WIN32
    Sleep((DWORD)ms);
#else
    struct timespec delay = { ms / 1000, (long)(ms % 1000) * 1000000L };
    while (nanosleep(&delay, &delay) != 0 && errno == EINTR) { }
#endif
}
'''

ENV_RUNTIME = r'''
static inline LFOption_Text lf_env_get(const char *name) {
#ifdef _WIN32
    int name_size = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, NULL, 0);
    if (name_size <= 0) return lf_none_Text();
    wchar_t *wide_name = (wchar_t *)malloc((size_t)name_size * sizeof(wchar_t));
    if (!wide_name) return lf_none_Text();
    (void)MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, wide_name, name_size);
    SetLastError(0);
    DWORD wide_size = GetEnvironmentVariableW(wide_name, NULL, 0);
    DWORD error = GetLastError();
    if (!wide_size && error == ERROR_ENVVAR_NOT_FOUND) { free(wide_name); return lf_none_Text(); }
    wchar_t *wide_value = (wchar_t *)calloc((size_t)wide_size + 1u, sizeof(wchar_t));
    if (!wide_value) { free(wide_name); return lf_none_Text(); }
    if (wide_size) (void)GetEnvironmentVariableW(wide_name, wide_value, wide_size + 1u);
    free(wide_name);
    int bytes = WideCharToMultiByte(CP_UTF8, 0, wide_value, -1, NULL, 0, NULL, NULL);
    if (bytes <= 0) { free(wide_value); return lf_none_Text(); }
    char *copy = (char *)malloc((size_t)bytes);
    if (copy) (void)WideCharToMultiByte(CP_UTF8, 0, wide_value, -1, copy, bytes, NULL, NULL);
    free(wide_value);
    return copy ? lf_some_Text(copy) : lf_none_Text();
#else
    const char *value = getenv(name);
    if (!value) return lf_none_Text();
    size_t size = strlen(value) + 1;
    char *copy = (char *)malloc(size);
    if (!copy) return lf_none_Text();
    memcpy(copy, value, size);
    return lf_some_Text(copy);
#endif
}
'''

TIMER_ONLY_POLL = r'''
typedef int lf_sock_t;
#define LF_BAD_SOCKET (-1)
static inline lf_sock_t lf_sock_get(int32_t id) { (void)id; return LF_BAD_SOCKET; }
#ifdef _WIN32
#define LF_READ_EVENT 1
#define LF_WRITE_EVENT 2
typedef struct { int fd; short events; short revents; } lf_pollfd_t;
static HANDLE _lf_wake_event;
static inline int lf_poll(lf_pollfd_t *fds, size_t count, int timeout) {
    (void)fds; (void)count;
    return WaitForSingleObject(_lf_wake_event, (DWORD)timeout) == WAIT_OBJECT_0;
}
#else
#include <poll.h>
#include <unistd.h>
#define LF_READ_EVENT POLLIN
#define LF_WRITE_EVENT POLLOUT
typedef struct pollfd lf_pollfd_t;
static inline int lf_poll(lf_pollfd_t *fds, size_t count, int timeout) { return poll(fds, count, timeout); }
#endif
'''

# Short values own their data. Longer values are immutable views into the
# source allocation. Never return a pointer into a by-value argument.
BYTES_RUNTIME = r'''
enum { LF_BYTES_INLINE = 16 };
typedef struct {
    int32_t len;
    union { unsigned char small[LF_BYTES_INLINE]; const unsigned char *ptr; } storage;
} LFBytes;
static inline const unsigned char *lf_bytes_data(const LFBytes *b) {
    return b->len <= LF_BYTES_INLINE ? b->storage.small : b->storage.ptr;
}
static inline LFBytes lf_bytes_view(const unsigned char *p, int32_t n) {
    LFBytes b = { .len = n };
    if (n > LF_BYTES_INLINE) b.storage.ptr = p;
    else if (n > 0) memcpy(b.storage.small, p, (size_t)n);
    return b;
}
static inline LFBytes lf_bytes_from_text(const char *s) {
    size_t n = s ? strlen(s) : 0;
    if (n > INT32_MAX) abort();
    return lf_bytes_view((const unsigned char *)s, (int32_t)n);
}
static inline int32_t lf_bytes_len(LFBytes b) { return b.len; }
static inline int32_t lf_bytes_at(LFBytes b, int32_t i) {
    return i >= 0 && i < b.len ? (int32_t)lf_bytes_data(&b)[i] : -1;
}
static inline LFBytes lf_bytes_slice(LFBytes b, int32_t start, int32_t end) {
    int32_t lo = start < 0 ? 0 : start > b.len ? b.len : start;
    int32_t hi = end > b.len ? b.len : end;
    return lf_bytes_view(lf_bytes_data(&b) + lo, hi > lo ? hi - lo : 0);
}
static inline int lf_bytes_cmp(LFBytes a, LFBytes b) {
    int32_t n = a.len < b.len ? a.len : b.len;
    int cmp = memcmp(lf_bytes_data(&a), lf_bytes_data(&b), (size_t)n);
    return cmp ? cmp : a.len - b.len;
}
'''

UTF8_RUNTIME = r'''
static inline int lf_text_utf8_valid(const unsigned char *data, size_t size) {
    for (size_t index = 0; index < size;) {
        unsigned char first = data[index];
        if (!first) return 0;
        if (first < 0x80) { index++; continue; }
        size_t width = first >= 0xc2 && first <= 0xdf ? 2u : first >= 0xe0 && first <= 0xef ? 3u : first >= 0xf0 && first <= 0xf4 ? 4u : 0u;
        if (!width || width > size - index) return 0;
        unsigned char second = data[index + 1];
        if (second < 0x80 || second > 0xbf) return 0;
        if ((first == 0xe0 && second < 0xa0) || (first == 0xed && second > 0x9f)
            || (first == 0xf0 && second < 0x90) || (first == 0xf4 && second > 0x8f)) return 0;
        for (size_t offset = 2; offset < width; ++offset) {
            if (data[index + offset] < 0x80 || data[index + offset] > 0xbf) return 0;
        }
        index += width;
    }
    return 1;
}
'''

DECODE_RUNTIME = r'''
static inline LFResult_Text_Text lf_text_from_utf8(LFArena *arena, LFBytes b) {
    const unsigned char *p = lf_bytes_data(&b);
    if (!lf_text_utf8_valid(p, (size_t)b.len)) return lf_err_Text_Text("invalid UTF-8 text");
    if (!b.len) return lf_ok_Text_Text("");
    char *text = (char *)lf_arena_alloc(arena, (size_t)b.len + 1u);
    if (!text) return lf_err_Text_Text("text_from_utf8 allocation failed");
    memcpy(text, p, (size_t)b.len);
    text[b.len] = '\0';
    return lf_ok_Text_Text(text);
}
'''

NET_RUNTIME = r'''
#ifdef _WIN32
typedef SOCKET lf_sock_t;
#define LF_BAD_SOCKET INVALID_SOCKET
#define LF_CLOSE_SOCKET closesocket
#define LF_READ_EVENT POLLRDNORM
#define LF_WRITE_EVENT POLLWRNORM
typedef int lf_socklen_t;
static INIT_ONCE _lf_net_once = INIT_ONCE_STATIC_INIT;
static BOOL CALLBACK _lf_net_start(PINIT_ONCE once, PVOID param, PVOID *ctx) {
    (void)once; (void)param; (void)ctx;
    WSADATA data;
    return WSAStartup(MAKEWORD(2, 2), &data) == 0;
}
static inline int lf_net_init(void) { return InitOnceExecuteOnce(&_lf_net_once, _lf_net_start, NULL, NULL) != 0; }
static inline int lf_net_wouldblock(void) { return WSAGetLastError() == WSAEWOULDBLOCK; }
static inline int lf_net_nonblock(lf_sock_t fd) { u_long mode = 1; return ioctlsocket(fd, FIONBIO, &mode) == 0; }
typedef WSAPOLLFD lf_pollfd_t;
static inline int lf_poll(lf_pollfd_t *fds, size_t count, int timeout) {
    if (!count) { Sleep((DWORD)timeout); return 0; }
    return WSAPoll(fds, (ULONG)count, timeout);
}
#else
typedef int lf_sock_t;
#define LF_BAD_SOCKET (-1)
#define LF_CLOSE_SOCKET close
#define LF_READ_EVENT POLLIN
#define LF_WRITE_EVENT POLLOUT
typedef socklen_t lf_socklen_t;
static inline int lf_net_init(void) { return 1; }
static inline int lf_net_wouldblock(void) { return errno == EAGAIN || errno == EWOULDBLOCK; }
static inline int lf_net_nonblock(lf_sock_t fd) { int flags = fcntl(fd, F_GETFL, 0); return flags >= 0 && fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0; }
typedef struct pollfd lf_pollfd_t;
static inline int lf_poll(lf_pollfd_t *fds, size_t count, int timeout) { return poll(fds, (nfds_t)count, timeout); }
#endif
static atomic_flag _lf_sock_lock = ATOMIC_FLAG_INIT;
typedef struct LFSocketEntry {
    int32_t id;
    lf_sock_t fd;
    struct LFSocketEntry *next;
} LFSocketEntry;
static LFSocketEntry **_lf_socks;
static size_t _lf_sock_capacity, _lf_sock_count;
static int32_t _lf_sock_next = 1;

static inline void lf_sock_lock(void) {
    while (atomic_flag_test_and_set_explicit(&_lf_sock_lock, memory_order_acquire)) { }
}
static inline void lf_sock_unlock(void) { atomic_flag_clear_explicit(&_lf_sock_lock, memory_order_release); }

// Bucket links are only valid while holding the lock.
static inline LFSocketEntry **lf_sock_find(int32_t id) {
    LFSocketEntry **link = &_lf_socks[(size_t)id % _lf_sock_capacity];
    while (*link && (*link)->id != id) link = &(*link)->next;
    return link;
}
static inline int lf_sock_grow(void) {
    if (_lf_sock_capacity > SIZE_MAX / 2 / sizeof(*_lf_socks)) return 0;
    size_t capacity = _lf_sock_capacity ? 2 * _lf_sock_capacity : 64;
    LFSocketEntry **table = (LFSocketEntry **)calloc(capacity, sizeof(*table));
    if (!table) return 0;
    for (size_t i = 0; i < _lf_sock_capacity; ++i) {
        LFSocketEntry *entry = _lf_socks[i];
        while (entry) {
            LFSocketEntry *next = entry->next;
            size_t bucket = (size_t)entry->id % capacity;
            entry->next = table[bucket];
            table[bucket] = entry;
            entry = next;
        }
    }
    free(_lf_socks);
    _lf_socks = table;
    _lf_sock_capacity = capacity;
    return 1;
}
static inline int32_t lf_sock_store(lf_sock_t fd) {
    LFSocketEntry *entry = (LFSocketEntry *)malloc(sizeof(*entry));
    lf_sock_lock();
    if (!entry || _lf_sock_count == INT32_MAX ||
        (_lf_sock_count == _lf_sock_capacity && !lf_sock_grow())) {
        lf_sock_unlock();
        free(entry);
        LF_CLOSE_SOCKET(fd);
        return 0;
    }
    int32_t id;
    LFSocketEntry **link;
    do {
        id = _lf_sock_next;
        _lf_sock_next = id == INT32_MAX ? 1 : id + 1;
        link = lf_sock_find(id);
    } while (*link);
    *entry = (LFSocketEntry){id, fd, NULL};
    *link = entry;
    ++_lf_sock_count;
    lf_sock_unlock();
    return id;
}
static inline lf_sock_t lf_sock_get(int32_t id) {
    lf_sock_lock();
    LFSocketEntry *entry = id > 0 && _lf_sock_count ? *lf_sock_find(id) : NULL;
    lf_sock_t fd = entry ? entry->fd : LF_BAD_SOCKET;
    lf_sock_unlock();
    return fd;
}
static inline void lf_tcp_close(int32_t id) {
    LFSocketEntry *entry = NULL;
    lf_sock_lock();
    if (id > 0 && _lf_sock_count) {
        LFSocketEntry **link = lf_sock_find(id);
        entry = *link;
        if (entry) {
            *link = entry->next;
            if (--_lf_sock_count == 0) {
                free(_lf_socks);
                _lf_socks = NULL;
                _lf_sock_capacity = 0;
            }
        }
    }
    lf_sock_unlock();
    if (entry) {
#ifdef LF_REACTOR_NET
        lf_reactor_closed(id);
#endif
        LF_CLOSE_SOCKET(entry->fd);
        free(entry);
    }
}
static inline void lf_net_wait(lf_sock_t fd, short events) {
    lf_pollfd_t pfd = {0};
    pfd.fd = fd;
    pfd.events = events;
    LF_NET_ENTER_BLOCK();
    (void)lf_poll(&pfd, 1, 100);
    LF_NET_EXIT_BLOCK();
}
static inline LFResult_Int32_Text lf_tcp_listen(const char *host, int32_t port) {
    if (!lf_net_init() || port < 0 || port > 65535) return lf_err_Int32_Text("tcp_listen failed");
    char service[8];
    snprintf(service, sizeof(service), "%d", (int)port);
    struct addrinfo hints = {0}, *addresses = NULL;
    hints.ai_family = AF_INET;
    hints.ai_socktype = SOCK_STREAM;
    hints.ai_flags = AI_PASSIVE;
    if (getaddrinfo(host, service, &hints, &addresses) != 0) return lf_err_Int32_Text("tcp_listen failed");
    lf_sock_t fd = LF_BAD_SOCKET;
    for (struct addrinfo *address = addresses; address; address = address->ai_next) {
        fd = socket(address->ai_family, address->ai_socktype, address->ai_protocol);
        if (fd == LF_BAD_SOCKET) continue;
        int reuse = 1;
#ifdef _WIN32
        (void)setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, (const char *)&reuse, sizeof(reuse));
#else
        (void)setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));
#endif
        if (bind(fd, address->ai_addr, (lf_socklen_t)address->ai_addrlen) == 0 && listen(fd, SOMAXCONN) == 0 && lf_net_nonblock(fd)) break;
        LF_CLOSE_SOCKET(fd);
        fd = LF_BAD_SOCKET;
    }
    freeaddrinfo(addresses);
    if (fd == LF_BAD_SOCKET) return lf_err_Int32_Text("tcp_listen failed");
    int32_t id = lf_sock_store(fd);
    return id ? lf_ok_Int32_Text(id) : lf_err_Int32_Text("socket table full");
}
static inline int32_t lf_tcp_listener_port(int32_t id) {
    lf_sock_t fd = lf_sock_get(id);
    struct sockaddr_in address = {0};
    lf_socklen_t size = (lf_socklen_t)sizeof(address);
    if (fd == LF_BAD_SOCKET || getsockname(fd, (struct sockaddr *)&address, &size) != 0) return 0;
    return (int32_t)ntohs(address.sin_port);
}
static inline LFResult_Int32_Text lf_tcp_connect(const char *host, int32_t port) {
    if (!lf_net_init() || port < 0 || port > 65535) return lf_err_Int32_Text("tcp_connect failed");
    char service[8];
    snprintf(service, sizeof(service), "%d", (int)port);
    struct addrinfo hints = {0}, *addresses = NULL;
    hints.ai_family = AF_INET;
    hints.ai_socktype = SOCK_STREAM;
    if (getaddrinfo(host, service, &hints, &addresses) != 0) return lf_err_Int32_Text("tcp_connect failed");
    lf_sock_t fd = LF_BAD_SOCKET;
    for (struct addrinfo *address = addresses; address; address = address->ai_next) {
        fd = socket(address->ai_family, address->ai_socktype, address->ai_protocol);
        if (fd == LF_BAD_SOCKET) continue;
        LF_NET_ENTER_BLOCK();
        int connected = connect(fd, address->ai_addr, (lf_socklen_t)address->ai_addrlen) == 0;
        LF_NET_EXIT_BLOCK();
        if (connected && lf_net_nonblock(fd)) break;
        LF_CLOSE_SOCKET(fd);
        fd = LF_BAD_SOCKET;
    }
    freeaddrinfo(addresses);
    if (fd == LF_BAD_SOCKET) return lf_err_Int32_Text("tcp_connect failed");
    int32_t id = lf_sock_store(fd);
    return id ? lf_ok_Int32_Text(id) : lf_err_Int32_Text("socket table full");
}
static inline LFResult_Int32_Text lf_tcp_accept(int32_t id, int async, int *wouldblock) {
    lf_sock_t listener = lf_sock_get(id);
    if (wouldblock) *wouldblock = 0;
    if (listener == LF_BAD_SOCKET) return lf_err_Int32_Text("tcp_accept failed");
    for (;;) {
        lf_sock_t fd = accept(listener, NULL, NULL);
        if (fd != LF_BAD_SOCKET) {
            if (!lf_net_nonblock(fd)) { LF_CLOSE_SOCKET(fd); return lf_err_Int32_Text("tcp_accept failed"); }
            int32_t handle = lf_sock_store(fd);
            return handle ? lf_ok_Int32_Text(handle) : lf_err_Int32_Text("socket table full");
        }
        if (!lf_net_wouldblock()) return lf_err_Int32_Text("tcp_accept failed");
        if (async) { if (wouldblock) *wouldblock = 1; return lf_err_Int32_Text("tcp_accept failed"); }
        lf_net_wait(listener, LF_READ_EVENT);
    }
}
/* A single recv preserves short reads and EOF. Do not keep a buffer parked
   across a Reactor retry. The caller owns any successful heap allocation. */
static inline int lf_net_recv(lf_sock_t fd, char *buffer, int32_t limit, int async, int *wouldblock) {
    for (;;) {
        int count = recv(fd, buffer, limit, 0);
        if (count >= 0) return count;
        if (!lf_net_wouldblock()) return -1;
        if (async) { if (wouldblock) *wouldblock = 1; return -1; }
        lf_net_wait(fd, LF_READ_EVENT);
    }
}
static inline LFResult_Text_Text lf_tcp_read(int32_t id, int32_t max_bytes, int async, int *wouldblock) {
    if (wouldblock) *wouldblock = 0;
    lf_sock_t fd = lf_sock_get(id);
    if (fd == LF_BAD_SOCKET || max_bytes <= 0) return lf_err_Text_Text("tcp_read failed");
    char *buffer = (char *)malloc((size_t)max_bytes + 1u);
    if (!buffer) return lf_err_Text_Text("tcp_read failed");
    int count = lf_net_recv(fd, buffer, max_bytes, async, wouldblock);
    if (count < 0 || count > max_bytes || !lf_text_utf8_valid((const unsigned char *)buffer, (size_t)count)) {
        free(buffer);
        return lf_err_Text_Text("tcp_read failed");
    }
    buffer[count] = '\0';
    return lf_ok_Text_Text(buffer);
}
static inline LFResult_Int32_Text lf_net_send(int32_t id, const char *data, size_t length, int async, int *wouldblock, const char *error) {
    lf_sock_t fd = lf_sock_get(id);
    if (wouldblock) *wouldblock = 0;
    if (fd == LF_BAD_SOCKET) return lf_err_Int32_Text(error);
    if (!length) return lf_ok_Int32_Text(0);
    if (length > INT32_MAX) length = INT32_MAX;
    for (;;) {
        int flags = 0;
#ifdef MSG_NOSIGNAL
        flags = MSG_NOSIGNAL;
#endif
        int count = send(fd, data, (int)length, flags);
        if (count >= 0) return lf_ok_Int32_Text(count);
        if (!lf_net_wouldblock()) return lf_err_Int32_Text(error);
        if (async) { if (wouldblock) *wouldblock = 1; return lf_err_Int32_Text(error); }
        lf_net_wait(fd, LF_WRITE_EVENT);
    }
}
static inline LFResult_Int32_Text lf_tcp_write(int32_t id, const char *data, int async, int *wouldblock) {
    return lf_net_send(id, data, strlen(data), async, wouldblock, "tcp_write failed");
}
'''

NET_BYTES_RUNTIME = r'''
static inline LFResult_Bytes_Text lf_tcp_read_bytes(int32_t id, int32_t limit, LFArena *arena, int async, int *wouldblock) {
    if (wouldblock) *wouldblock = 0;
    lf_sock_t fd = lf_sock_get(id);
    if (fd == LF_BAD_SOCKET || limit <= 0) return lf_err_Bytes_Text("tcp_read_bytes failed");
    unsigned char scratch[1024];
    unsigned char *p = (size_t)limit <= sizeof(scratch) ? scratch : (unsigned char *)malloc((size_t)limit);
    if (!p) return lf_err_Bytes_Text("tcp_read_bytes failed");
    int count = lf_net_recv(fd, (char *)p, limit, async, wouldblock);
    if (count < 0) {
        if (p != scratch) free(p);
        return lf_err_Bytes_Text("tcp_read_bytes failed");
    }
    LFBytes b = { .len = count };
    if (count <= LF_BYTES_INLINE) {
        memcpy(b.storage.small, p, (size_t)count);
    } else {
        unsigned char *data = (unsigned char *)lf_arena_alloc(arena, (size_t)count);
        if (!data) {
            if (p != scratch) free(p);
            return lf_err_Bytes_Text("tcp_read_bytes failed");
        }
        memcpy(data, p, (size_t)count);
        b.storage.ptr = data;
    }
    if (p != scratch) free(p);
    return lf_ok_Bytes_Text(b);
}
static inline LFResult_Int32_Text lf_tcp_write_bytes(int32_t id, LFBytes b, int async, int *wouldblock) {
    return lf_net_send(id, (const char *)lf_bytes_data(&b), (size_t)b.len, async, wouldblock, "tcp_write_bytes failed");
}
'''

CONNECT_RUNTIME = r'''
// One outstanding handshake per stackless frame. Only publish a connected fd.
typedef struct {
    struct addrinfo *addresses, *next;
    lf_sock_t fd;
} LFConnect;
static inline LFResult_Int32_Text lf_tcp_connect_poll(LFConnect *state, const char *host, int32_t port, int *pending) {
    *pending = 0;
    if (state->addresses) {
        int error = 0;
        lf_socklen_t size = sizeof(error);
        if (getsockopt(state->fd, SOL_SOCKET, SO_ERROR, (char *)&error, &size) == 0 && !error) {
            struct sockaddr_storage peer;
            size = sizeof(peer);
            if (getpeername(state->fd, (struct sockaddr *)&peer, &size) == 0) goto connected;
        }
        LF_CLOSE_SOCKET(state->fd);
    } else {
        if (!lf_net_init() || port < 0 || port > 65535) return lf_err_Int32_Text("tcp_connect failed");
        char service[8];
        snprintf(service, sizeof(service), "%d", (int)port);
        struct addrinfo hints = {0};
        hints.ai_family = AF_INET;
        hints.ai_socktype = SOCK_STREAM;
        _lf_rt_enter_block();
        int status = getaddrinfo(host, service, &hints, &state->addresses);
        _lf_rt_exit_block();
        if (status != 0) {
            state->addresses = NULL;
            return lf_err_Int32_Text("tcp_connect failed");
        }
        state->next = state->addresses;
    }
    while (state->next) {
        struct addrinfo *address = state->next;
        state->next = address->ai_next;
        state->fd = socket(address->ai_family, address->ai_socktype, address->ai_protocol);
        if (state->fd == LF_BAD_SOCKET) continue;
        if (lf_net_nonblock(state->fd)) {
            if (connect(state->fd, address->ai_addr, (lf_socklen_t)address->ai_addrlen) == 0) goto connected;
#ifdef _WIN32
            if (lf_net_wouldblock()) {
#else
            if (errno == EINPROGRESS || lf_net_wouldblock()) {
#endif
                *pending = 1;
                return (LFResult_Int32_Text){0};
            }
        }
        LF_CLOSE_SOCKET(state->fd);
    }
    freeaddrinfo(state->addresses);
    *state = (LFConnect){0};
    return lf_err_Int32_Text("tcp_connect failed");
connected:
    freeaddrinfo(state->addresses);
    int32_t id = lf_sock_store(state->fd);
    *state = (LFConnect){0};
    return id ? lf_ok_Int32_Text(id) : lf_err_Int32_Text("socket table full");
}
'''


REACTOR_RUNTIME = r'''
typedef struct LFReactorWait {
    uint64_t deadline_ms;
    lf_sock_t fd;
    short events;
    LFCoroWaiter waiter;
    int done;
    int32_t socket_id;
    struct LFReactorWait *next;
} LFReactorWait;
static LFMutexBase _lf_reactor_mu;
static LFReactorWait *_lf_reactor_waits = NULL;
static LFReactorWait **_lf_timers;
static size_t _lf_timer_count, _lf_timer_capacity;
static size_t _lf_watch_count;
static int _lf_wake_pending;
static lf_sock_t _lf_wake_read = LF_BAD_SOCKET;

#if defined(_WIN32) && defined(LF_REACTOR_NET)
static SOCKET _lf_wake_write;
static void lf_wake_init(void) {
    if (!lf_net_init()) abort();
    SOCKET listener = socket(AF_INET, SOCK_STREAM, 0);
    struct sockaddr_in address = {0}, peer = {0}, local = {0};
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    int size = sizeof(address), yes = 1;
    _lf_wake_write = socket(AF_INET, SOCK_STREAM, 0);
    if (bind(listener, (struct sockaddr *)&address, size) ||
        getsockname(listener, (struct sockaddr *)&address, &size) ||
        listen(listener, 1) ||
        connect(_lf_wake_write, (struct sockaddr *)&address, size) ||
        getsockname(_lf_wake_write, (struct sockaddr *)&local, &size)) abort();
    _lf_wake_read = accept(listener, (struct sockaddr *)&peer, &size);
    closesocket(listener);
    if (_lf_wake_read == INVALID_SOCKET || peer.sin_port != local.sin_port ||
        peer.sin_addr.s_addr != local.sin_addr.s_addr) abort();
    (void)setsockopt(_lf_wake_write, IPPROTO_TCP, TCP_NODELAY, (const char *)&yes, sizeof(yes));
}
static void lf_wake_send(void) { if (send(_lf_wake_write, "x", 1, 0) != 1) abort(); }
static void lf_wake_drain(void) { char c; if (recv(_lf_wake_read, &c, 1, 0) != 1) abort(); }
#elif defined(_WIN32)
static void lf_wake_init(void) {
    _lf_wake_event = CreateEvent(NULL, FALSE, FALSE, NULL);
    if (!_lf_wake_event) abort();
}
static void lf_wake_send(void) { SetEvent(_lf_wake_event); }
static void lf_wake_drain(void) { }
#else
static int _lf_wake_write;
static void lf_wake_init(void) {
    int ends[2];
    if (pipe(ends)) abort();
    _lf_wake_read = ends[0];
    _lf_wake_write = ends[1];
}
static void lf_wake_send(void) {
    while (write(_lf_wake_write, "x", 1) != 1) if (errno != EINTR) abort();
}
static void lf_wake_drain(void) {
    char c;
    while (read(_lf_wake_read, &c, 1) != 1) if (errno != EINTR) abort();
}
#endif

// The reactor lock protects a single outstanding wake byte.
static void lf_wake_locked(void) {
    if (!_lf_wake_pending) {
        _lf_wake_pending = 1;
        lf_wake_send();
    }
}
#ifdef LF_REACTOR_NET
static atomic_int _lf_reactor_started;
static void lf_reactor_closed(int32_t id) {
    if (!atomic_load(&_lf_reactor_started)) return;
    lf_mutex_base_lock(&_lf_reactor_mu);
    for (LFReactorWait *node = _lf_reactor_waits; node; node = node->next) {
        if (node->socket_id == id) {
            node->done = 1;
            lf_wake_locked();
        }
    }
    lf_mutex_base_unlock(&_lf_reactor_mu);
}
#endif
static void lf_reactor_prepare(void) {
    lf_mutex_base_init(&_lf_reactor_mu);
    lf_wake_init();
#ifdef LF_REACTOR_NET
    atomic_store(&_lf_reactor_started, 1);
#endif
}
static void lf_timer_push(LFReactorWait *node) {
    if (_lf_timer_count == _lf_timer_capacity) {
        size_t cap = _lf_timer_capacity ? _lf_timer_capacity * 2 : 32;
        if (cap <= _lf_timer_capacity || cap > SIZE_MAX / sizeof(*_lf_timers)) abort();
        _lf_timers = (LFReactorWait **)realloc(_lf_timers, cap * sizeof(*_lf_timers));
        if (!_lf_timers) abort();
        _lf_timer_capacity = cap;
    }
    size_t i = _lf_timer_count++;
    while (i && _lf_timers[(i-1)/2]->deadline_ms > node->deadline_ms) {
        _lf_timers[i] = _lf_timers[(i-1)/2];
        i = (i-1)/2;
    }
    _lf_timers[i] = node;
}
static LFReactorWait *lf_timer_pop(void) {
    LFReactorWait *first = _lf_timers[0], *last = _lf_timers[--_lf_timer_count];
    size_t i = 0;
    while (2*i+1 < _lf_timer_count) {
        size_t child = 2*i+1;
        if (child+1 < _lf_timer_count && _lf_timers[child+1]->deadline_ms < _lf_timers[child]->deadline_ms) ++child;
        if (_lf_timers[child]->deadline_ms >= last->deadline_ms) break;
        _lf_timers[i] = _lf_timers[child];
        i = child;
    }
    if (_lf_timer_count) _lf_timers[i] = last;
    return first;
}
static void _lf_reactor_loop(void);
#ifdef _WIN32
static INIT_ONCE _lf_reactor_once = INIT_ONCE_STATIC_INIT;
static unsigned __stdcall _lf_reactor_entry(void *unused) { (void)unused; _lf_reactor_loop(); return 0; }
static BOOL CALLBACK _lf_reactor_start(PINIT_ONCE once, PVOID param, PVOID *ctx) {
    (void)once; (void)param; (void)ctx;
    lf_reactor_prepare();
    uintptr_t handle = _beginthreadex(NULL, 0, _lf_reactor_entry, NULL, 0, NULL);
    if (!handle) return FALSE;
    CloseHandle((HANDLE)handle);
    return TRUE;
}
static void lf_reactor_init(void) { if (!InitOnceExecuteOnce(&_lf_reactor_once, _lf_reactor_start, NULL, NULL)) abort(); }
#else
static pthread_once_t _lf_reactor_once = PTHREAD_ONCE_INIT;
static void *_lf_reactor_entry(void *unused) { (void)unused; _lf_reactor_loop(); return NULL; }
static void _lf_reactor_start(void) {
    lf_reactor_prepare();
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
    pthread_t thread;
    if (pthread_create(&thread, &attr, _lf_reactor_entry, NULL) != 0) abort();
    pthread_attr_destroy(&attr);
}
static void lf_reactor_init(void) { pthread_once(&_lf_reactor_once, _lf_reactor_start); }
#endif
static void lf_reactor_register(uint64_t deadline, int32_t id, lf_sock_t fd, short events, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    lf_reactor_init();
    LFReactorWait *node = (LFReactorWait *)calloc(1, sizeof(*node));
    if (!node) abort();
    node->deadline_ms = deadline;
    node->fd = fd;
    node->events = events;
    node->waiter = *waiter;
    node->waiter.poll = poll;
    node->waiter.frame = frame;
    lf_mutex_base_lock(&_lf_reactor_mu);
    if (events) {
        node->socket_id = id;
        node->done = id && lf_sock_get(id) != fd;
        node->next = _lf_reactor_waits;
        _lf_reactor_waits = node;
        ++_lf_watch_count;
        lf_wake_locked();
    } else {
        int earlier = !_lf_timer_count || deadline < _lf_timers[0]->deadline_ms;
        lf_timer_push(node);
        if (earlier) lf_wake_locked();
    }
    lf_mutex_base_unlock(&_lf_reactor_mu);
}
static inline int lf_sleep_ms_park(int32_t ms, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    if (ms <= 0) return 0;
    lf_reactor_register(lf_clock_raw_ms() + (uint64_t)ms, 0, LF_BAD_SOCKET, 0, waiter, poll, frame);
    return 1;
}
static inline int lf_net_park(int32_t id, short events, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    lf_sock_t fd = lf_sock_get(id);
    if (fd == LF_BAD_SOCKET) return 0;
    lf_reactor_register(0, id, fd, events, waiter, poll, frame);
    return 1;
}
static inline int lf_net_park_read(int32_t id, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    return lf_net_park(id, LF_READ_EVENT, waiter, poll, frame);
}
static inline int lf_net_park_write(int32_t id, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    return lf_net_park(id, LF_WRITE_EVENT, waiter, poll, frame);
}
static void _lf_reactor_loop(void) {
    size_t capacity = 0;
    lf_pollfd_t *fds = NULL;
    LFReactorWait **nodes = NULL;
    for (;;) {
        lf_mutex_base_lock(&_lf_reactor_mu);
        if (_lf_watch_count >= capacity) {
            size_t cap = capacity ? capacity : 16;
            while (cap <= _lf_watch_count) {
                if (cap > SIZE_MAX / 2 / sizeof(*fds) || cap > SIZE_MAX / 2 / sizeof(*nodes)) abort();
                cap *= 2;
            }
            fds = (lf_pollfd_t *)realloc(fds, cap * sizeof(*fds));
            nodes = (LFReactorWait **)realloc(nodes, cap * sizeof(*nodes));
            if (!fds || !nodes) abort();
            capacity = cap;
        }
        size_t count = 1;
        fds[0] = (lf_pollfd_t){_lf_wake_read, LF_READ_EVENT, 0};
        int timeout = -1;
        if (_lf_timer_count) {
            uint64_t now = lf_clock_raw_ms(), due = _lf_timers[0]->deadline_ms;
            timeout = due <= now ? 0 : due - now > INT32_MAX ? INT32_MAX : (int)(due - now);
        }
        for (LFReactorWait *node = _lf_reactor_waits; node; node = node->next) {
            if (node->done) { timeout = 0; continue; }
            fds[count] = (lf_pollfd_t){node->fd, node->events, 0};
            nodes[count++] = node;
        }
        lf_mutex_base_unlock(&_lf_reactor_mu);
        int result = lf_poll(fds, count, timeout);
        lf_mutex_base_lock(&_lf_reactor_mu);
        if (result > 0 && (fds[0].revents || _lf_wake_read == LF_BAD_SOCKET)) {
            lf_wake_drain();
            _lf_wake_pending = 0;
        }
        for (size_t i = 1; i < count; ++i) {
            if (fds[i].revents) nodes[i]->done = 1;
        }
        uint64_t now = lf_clock_raw_ms();
        LFReactorWait *ready = NULL;
        while (_lf_timer_count && _lf_timers[0]->deadline_ms <= now) {
            LFReactorWait *timer = lf_timer_pop();
            timer->next = ready;
            ready = timer;
        }
        LFReactorWait **cursor = &_lf_reactor_waits;
        while (*cursor) {
            LFReactorWait *node = *cursor;
            if (node->done) {
                --_lf_watch_count;
                *cursor = node->next;
                node->next = ready;
                ready = node;
            } else cursor = &node->next;
        }
        lf_mutex_base_unlock(&_lf_reactor_mu);
        while (ready) {
            LFReactorWait *node = ready;
            ready = node->next;
            _lf_rt_requeue_coro(node->waiter.poll, node->waiter.frame);
            free(node);
        }
    }
}
'''
