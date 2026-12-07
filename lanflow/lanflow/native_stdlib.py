"""On-demand C11 clock, environment, socket, and reactor support."""

NATIVE_BUILTINS = frozenset({
    "now_ms", "sleep_ms", "env_get", "tcp_listen", "tcp_listener_port",
    "tcp_accept", "tcp_connect", "tcp_read", "tcp_write", "tcp_close",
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
    if any(name.startswith("tcp_") for name in builtins):
        sections.append(NET_RUNTIME.replace("LF_NET_ENTER_BLOCK();", "_lf_rt_enter_block();" if uses_concurrency else "((void)0);")
                        .replace("LF_NET_EXIT_BLOCK();", "_lf_rt_exit_block();" if uses_concurrency else "((void)0);"))
    if uses_reactor:
        if not any(name.startswith("tcp_") for name in builtins):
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
#define LF_READ_EVENT 1
#define LF_WRITE_EVENT 2
typedef struct { int fd; short events; short revents; } lf_pollfd_t;
static inline lf_sock_t lf_sock_get(int32_t id) { (void)id; return LF_BAD_SOCKET; }
static inline int lf_poll(lf_pollfd_t *fds, size_t count, int timeout) {
    (void)fds; (void)count; lf_sleep_ms(timeout); return 0;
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
static lf_sock_t _lf_socks[4096];
static unsigned char _lf_sock_used[4096];
static inline void lf_sock_lock(void) {
    while (atomic_flag_test_and_set_explicit(&_lf_sock_lock, memory_order_acquire)) { }
}
static inline void lf_sock_unlock(void) { atomic_flag_clear_explicit(&_lf_sock_lock, memory_order_release); }
static inline int32_t lf_sock_store(lf_sock_t fd) {
    lf_sock_lock();
    for (int32_t id = 1; id < 4096; ++id) {
        if (!_lf_sock_used[id]) {
            _lf_sock_used[id] = 1;
            _lf_socks[id] = fd;
            lf_sock_unlock();
            return id;
        }
    }
    lf_sock_unlock();
    LF_CLOSE_SOCKET(fd);
    return 0;
}
static inline lf_sock_t lf_sock_get(int32_t id) {
    lf_sock_t fd = LF_BAD_SOCKET;
    lf_sock_lock();
    if (id > 0 && id < 4096 && _lf_sock_used[id]) fd = _lf_socks[id];
    lf_sock_unlock();
    return fd;
}
static inline void lf_tcp_close(int32_t id) {
    lf_sock_t fd = LF_BAD_SOCKET;
    lf_sock_lock();
    if (id > 0 && id < 4096 && _lf_sock_used[id]) {
        fd = _lf_socks[id];
        _lf_sock_used[id] = 0;
    }
    lf_sock_unlock();
    if (fd != LF_BAD_SOCKET) LF_CLOSE_SOCKET(fd);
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
static inline int lf_net_utf8_valid(const unsigned char *data, size_t size) {
    for (size_t index = 0; index < size;) {
        unsigned char first = data[index];
        if (!first) return 0;
        if (first < 0x80) { index++; continue; }
        size_t width = first >= 0xc2 && first <= 0xdf ? 2u : first >= 0xe0 && first <= 0xef ? 3u : first >= 0xf0 && first <= 0xf4 ? 4u : 0u;
        if (!width || index + width > size) return 0;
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
static inline LFResult_Text_Text lf_tcp_read(int32_t id, int32_t max_bytes, int async, int *wouldblock) {
    lf_sock_t fd = lf_sock_get(id);
    if (wouldblock) *wouldblock = 0;
    if (fd == LF_BAD_SOCKET || max_bytes <= 0) return lf_err_Text_Text("tcp_read failed");
    char *buffer = (char *)malloc((size_t)max_bytes + 1u);
    if (!buffer) return lf_err_Text_Text("tcp_read failed");
    for (;;) {
        int count = recv(fd, buffer, max_bytes, 0);
        if (count >= 0) {
            if (!lf_net_utf8_valid((const unsigned char *)buffer, (size_t)count)) {
                free(buffer);
                return lf_err_Text_Text("tcp_read failed");
            }
            buffer[count] = '\0';
            return lf_ok_Text_Text(buffer);
        }
        if (!lf_net_wouldblock()) { free(buffer); return lf_err_Text_Text("tcp_read failed"); }
        if (async) {
            free(buffer);
            if (wouldblock) *wouldblock = 1;
            return lf_err_Text_Text("tcp_read failed");
        }
        lf_net_wait(fd, LF_READ_EVENT);
    }
}
static inline LFResult_Int32_Text lf_tcp_write(int32_t id, const char *data, int async, int *wouldblock) {
    lf_sock_t fd = lf_sock_get(id);
    if (wouldblock) *wouldblock = 0;
    if (fd == LF_BAD_SOCKET) return lf_err_Int32_Text("tcp_write failed");
    size_t length = strlen(data);
    if (!length) return lf_ok_Int32_Text(0);
    if (length > INT32_MAX) length = INT32_MAX;
    for (;;) {
        int flags = 0;
#ifdef MSG_NOSIGNAL
        flags = MSG_NOSIGNAL;
#endif
        int count = send(fd, data, (int)length, flags);
        if (count >= 0) return lf_ok_Int32_Text(count);
        if (!lf_net_wouldblock()) return lf_err_Int32_Text("tcp_write failed");
        if (async) { if (wouldblock) *wouldblock = 1; return lf_err_Int32_Text("tcp_write failed"); }
        lf_net_wait(fd, LF_WRITE_EVENT);
    }
}
'''

REACTOR_RUNTIME = r'''
typedef struct LFReactorWait {
    uint64_t deadline_ms;
    lf_sock_t fd;
    short events;
    LFCoroWaiter waiter;
    int done;
    struct LFReactorWait *next;
} LFReactorWait;
static LFMutexBase _lf_reactor_mu;
static LFReactorWait *_lf_reactor_waits = NULL;
static void _lf_reactor_loop(void);
#ifdef _WIN32
static INIT_ONCE _lf_reactor_once = INIT_ONCE_STATIC_INIT;
static unsigned __stdcall _lf_reactor_entry(void *unused) { (void)unused; _lf_reactor_loop(); return 0; }
static BOOL CALLBACK _lf_reactor_start(PINIT_ONCE once, PVOID param, PVOID *ctx) {
    (void)once; (void)param; (void)ctx;
    lf_mutex_base_init(&_lf_reactor_mu);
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
    lf_mutex_base_init(&_lf_reactor_mu);
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
    pthread_t thread;
    if (pthread_create(&thread, &attr, _lf_reactor_entry, NULL) != 0) abort();
    pthread_attr_destroy(&attr);
}
static void lf_reactor_init(void) { pthread_once(&_lf_reactor_once, _lf_reactor_start); }
#endif
static void lf_reactor_register(uint64_t deadline, lf_sock_t fd, short events, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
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
    node->next = _lf_reactor_waits;
    _lf_reactor_waits = node;
    lf_mutex_base_unlock(&_lf_reactor_mu);
}
static inline int lf_sleep_ms_park(int32_t ms, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    if (ms <= 0) return 0;
    lf_reactor_register(lf_clock_raw_ms() + (uint64_t)ms, LF_BAD_SOCKET, 0, waiter, poll, frame);
    return 1;
}
static inline int lf_net_park(int32_t id, short events, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    lf_sock_t fd = lf_sock_get(id);
    if (fd == LF_BAD_SOCKET) return 0;
    lf_reactor_register(0, fd, events, waiter, poll, frame);
    return 1;
}
static inline int lf_net_park_read(int32_t id, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    return lf_net_park(id, LF_READ_EVENT, waiter, poll, frame);
}
static inline int lf_net_park_write(int32_t id, LFCoroWaiter *waiter, LFCoroPollFn poll, void *frame) {
    return lf_net_park(id, LF_WRITE_EVENT, waiter, poll, frame);
}
static void _lf_reactor_loop(void) {
    for (;;) {
        size_t count = 0;
        int timeout = 10;
        uint64_t now = lf_clock_raw_ms();
        lf_mutex_base_lock(&_lf_reactor_mu);
        for (LFReactorWait *node = _lf_reactor_waits; node; node = node->next) {
            if (node->events) count++;
            else if (node->deadline_ms <= now) timeout = 0;
            else if (node->deadline_ms - now < (uint64_t)timeout) timeout = (int)(node->deadline_ms - now);
        }
        lf_pollfd_t *fds = count ? (lf_pollfd_t *)calloc(count, sizeof(*fds)) : NULL;
        LFReactorWait **nodes = count ? (LFReactorWait **)malloc(count * sizeof(*nodes)) : NULL;
        if (count && (!fds || !nodes)) abort();
        size_t index = 0;
        for (LFReactorWait *node = _lf_reactor_waits; node; node = node->next) {
            if (node->events) { fds[index].fd = node->fd; fds[index].events = node->events; nodes[index++] = node; }
        }
        lf_mutex_base_unlock(&_lf_reactor_mu);
        int poll_result = lf_poll(fds, count, timeout);
        now = lf_clock_raw_ms();
        for (size_t idx = 0; idx < count; ++idx) if (poll_result < 0 || fds[idx].revents) nodes[idx]->done = 1;
        free(fds);
        free(nodes);
        lf_mutex_base_lock(&_lf_reactor_mu);
        LFReactorWait *ready = NULL;
        LFReactorWait **cursor = &_lf_reactor_waits;
        while (*cursor) {
            LFReactorWait *node = *cursor;
            if (node->done || (!node->events && node->deadline_ms <= now)) {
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
