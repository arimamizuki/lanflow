/* Exercise the actual C runtime used by both bootstrap backends.
   Run only in the temporary directory created by check_resources.py. */
#include "lf_boot.h"
#ifdef _WIN32
#include <psapi.h>
static long handles(void) {
    DWORD n;
    return GetProcessHandleCount(GetCurrentProcess(), &n) ? (long)n : -1;
}
static long long resident(void) {
    PROCESS_MEMORY_COUNTERS m;
    return GetProcessMemoryInfo(GetCurrentProcess(), &m, sizeof m) ? (long long)m.WorkingSetSize : -1;
}
#else
#include <dirent.h>
static long handles(void) {
    DIR *d = opendir("/proc/self/fd");
    if (!d) return -1;
    long n = 0;
    struct dirent *entry;
    while ((entry = readdir(d))) if (entry->d_name[0] != '.') ++n;
    closedir(d);
    return n - 1; /* Exclude the measurement's own directory descriptor. */
}
static long long resident(void) {
    FILE *f = fopen("/proc/self/statm", "r");
    if (!f) return -1;
    long long total, pages;
    int ok = fscanf(f, "%lld %lld", &total, &pages);
    fclose(f);
    return ok == 2 ? pages * sysconf(_SC_PAGESIZE) : -1;
}
#endif

static void sample(int rounds, const char *phase) {
    size_t blocks = 0, tasks = 0, used = 0;
    b_lock();
    for (BTask *t = b_tasks; t; t = t->next) ++tasks;
    /* No single allocation in this probe exceeds the 64 KiB block size. */
    for (BBlock *p = b_blocks; p; p = p->prev) {
        ++blocks;
        used += 65536 - p->left;
    }
    b_unlock();
    printf("{\"phase\":\"%s\",\"rounds\":%d,\"handles\":%ld,\"rss_bytes\":%lld,"
           "\"blocks\":%zu,\"arena_used_bytes\":%zu,\"registered_tasks\":%zu}\n",
           phase, rounds, handles(), resident(), blocks, used, tasks);
    fflush(stdout);
}

static BV worker(BV env, BV unused) {
    (void)unused;
    BV text = b_concat(bt("retained"), bt(" value"));
    if (env.items[1].i) b_error = text.s;
    return text;
}

static int cycle(int index) {
    BV cap = b_file_cap(), path = bt("sample.txt");
    if (!b_is_ok(b_write_file(cap, path, bt("abc"))).i) return 1;
    if (strcmp(b_must(b_read_file(cap, path)).s, "abc")) return 2;
    if (b_is_ok(b_read_file(cap, bt("missing.txt"))).i) return 3;
    BV fd = b_must(b_tcp_listen(bt("127.0.0.1"), bi(0)));
    if (b_tcp_listener_port(fd).i <= 0) return 4;
    b_tcp_close(fd);
    if (b_tcp_listener_port(fd).i) return 5;
    BV q = b_channel(bi(0)), token = b_cancel_token();
    b_cancel(token);
    if (b_is_some(b_recv_cancel(q, token)).i) return 6;
    b_close(q);
    BV mutex = b_mutex(bi(0));
    b_mutex_lock(mutex);
    b_mutex_set(mutex, bi(42));
    b_mutex_unlock(mutex);
    if (b_mutex_get(mutex).i != 42) return 7;
    BV fn = b_closure(worker, 1);
    fn.items[1] = bi(index & 1);
    BV job = b_launch(fn);
    for (int i = 0; i < 2; i++) {
        BV v = b_await(job);
        if (!!b_error != (index & 1) || (b_error && strcmp(b_error, "retained value"))) return 8;
        if (strcmp(v.s, "retained value")) return 9;
        b_error = NULL;
    }
    return 0;
}

int main(int argc, char **argv) {
    b_start(argc, argv);
    const int rounds = 256;
    for (int i = 0; i < 4; ++i) if (cycle(i)) return 10;
    b_status(bi(0));
    sample(0, "warm");
    BV saved = b_launch(b_closure(worker, 1));
    b_await(saved);
    for (int i = 1; i <= rounds; ++i) {
        int code = cycle(i);
        if (code) return code;
        if (i % 64 == 0) sample(i, "running");
    }
    if (strcmp(b_await(saved).s, "retained value")) return 11;
    b_launch(b_closure(worker, 1));
    b_status(bi(0));
    sample(rounds, "drained");
    b_finish();
    sample(rounds, "released");
    return 0;
}
