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
static long long peak_rss(void) {
    PROCESS_MEMORY_COUNTERS m;
    return GetProcessMemoryInfo(GetCurrentProcess(), &m, sizeof m) ? (long long)m.PeakWorkingSetSize : -1;
}
#else
#include <sys/resource.h>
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
static long long peak_rss(void) {
#ifdef __linux__
    /* ru_maxrss can retain the launcher's pre-exec high water mark. VmHWM
       belongs to this image's memory map and is reset by exec. */
    FILE *f = fopen("/proc/self/status", "r");
    if (!f) return -1;
    char line[256];
    long long kb = -1;
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "VmHWM: %lld kB", &kb) == 1) break;
    }
    fclose(f);
    return kb >= 0 ? kb * 1024 : -1;
#else
    struct rusage u;
    return getrusage(RUSAGE_SELF,&u)==0 ? (long long)u.ru_maxrss*1024 : -1;
#endif
}
#endif
