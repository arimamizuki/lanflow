/* Single-threaded process and filesystem primitives for the native driver.
   No shell. All policy, arguments and pipeline decisions live in driver.lf. */
#ifndef _WIN32
#define _XOPEN_SOURCE 700
#endif
#include "../lf_boot.h"
#include <errno.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#else
#include <fcntl.h>
#include <spawn.h>
#include <sys/stat.h>
#include <sys/wait.h>
extern char **environ;
#endif

/* This translation unit owns a separate scratch arena. The driver calls
   driver_self once at startup. FFI Text results are copied by the runtime. */
const char *driver_self(void) {
    if (atexit(b_finish)) b_fail("driver cleanup failed");
#ifdef _WIN32
    wchar_t path[32768];
    DWORD n = GetModuleFileNameW(NULL, path, 32768);
    return n && n < 32768 ? b_utf8(path).s : "";
#else
    char *path = b_alloc(PATH_MAX + 1, 1);
    ssize_t n = readlink("/proc/self/exe", path, PATH_MAX);
    return n > 0 && n < PATH_MAX ? path : "";
#endif
}

const char *driver_path(const char *name) {
    if (!*name) return "";
#ifdef _WIN32
    const wchar_t *input = b_wide(name);
    wchar_t path[32768];
    DWORD n = input ? GetFullPathNameW(input, 32768, path, NULL) : 0;
    if (!n || n >= 32768) return "";
    /* Python's Path.resolve expands 8.3 aliases in the v1 package lock. */
    wchar_t expanded[32768];
    n=GetLongPathNameW(path,expanded,32768);
    return b_utf8(n && n < 32768 ? expanded : path).s;
#else
    char *path = b_alloc(PATH_MAX, 1);
    if (realpath(name, path)) return path;
    if (*name == '/') return name;
    char cwd[PATH_MAX];
    if (!getcwd(cwd, sizeof cwd)) return "";
    int n = snprintf(path, PATH_MAX, "%s/%s", cwd, name);
    return n > 0 && n < PATH_MAX ? path : "";
#endif
}

int32_t driver_kind(const char *path) {
#ifdef _WIN32
    DWORD attr = GetFileAttributesW(b_wide(path));
    if (attr == INVALID_FILE_ATTRIBUTES) return 0;
    return attr & FILE_ATTRIBUTE_DIRECTORY ? 2 : 1;
#else
    struct stat st;
    if (stat(path, &st)) return 0;
    return S_ISDIR(st.st_mode) ? 2 : (S_ISREG(st.st_mode) ? 1 : 0);
#endif
}

const char *driver_tool(const char *name) {
#ifdef _WIN32
    wchar_t path[32768];
    DWORD n=SearchPathW(NULL,b_wide(name),L".exe",32768,path,NULL);
    return n && n<32768 ? b_utf8(path).s : "";
#else
    if(strchr(name,'/')) return access(name,X_OK) ? "" : name;
    const char *path=getenv("PATH");
    if(!path) return "";
    char buf[PATH_MAX];
    while(1) {
        const char *sep=strchr(path,':');
        size_t len=sep?(size_t)(sep-path):strlen(path);
        if(len+strlen(name)+2<sizeof buf) {
            int n=snprintf(buf,sizeof buf,"%.*s/%s",len?(int)len:1,len?path:".",name);
            if(n>0 && n<PATH_MAX && !access(buf,X_OK) && driver_kind(buf)==1) {
                char *tool=b_alloc(n+1,1);
                return strcpy(tool,buf);
            }
        }
        if(!sep) break;
        path=sep+1;
    }
    return "";
#endif
}

const char *driver_temp(const char *parent) {
    char *name = b_alloc(strlen(parent) + 64, 1);
#ifdef _WIN32
    for (int i=0; i<256; i++) {
        sprintf(name, "%s/.lf-tmp-%lu-%d", parent, (unsigned long)GetCurrentProcessId(), i);
        if (CreateDirectoryW(b_wide(name), NULL)) return name;
        if (GetLastError() != ERROR_ALREADY_EXISTS) break;
    }
    return "";
#else
    sprintf(name, "%s/.lf-tmp-XXXXXX", parent);
    return mkdtemp(name) ? name : "";
#endif
}

int32_t driver_move(const char *src, const char *dest) {
#ifdef _WIN32
    return MoveFileExW(b_wide(src), b_wide(dest), MOVEFILE_REPLACE_EXISTING) ? 0 : 1;
#else
    return !!rename(src, dest);
#endif
}

int32_t driver_remove(const char *path) {
#ifdef _WIN32
    const wchar_t *p=b_wide(path);
    return (driver_kind(path) == 2 ? RemoveDirectoryW(p) : DeleteFileW(p)) ? 0 : 1;
#else
    return !!remove(path);
#endif
}

#include "files.inc"

void driver_note(const char *msg) { fprintf(stderr,"%s\n",msg); }
int32_t driver_print(const char *name, int32_t error) {
    FILE *in=b_open_file(bt(name),0), *out=error?stderr:stdout;
    if (!in) return 1;
#ifdef _WIN32
    /* Forward the compiler's own CRLF bytes without another translation. */
    fflush(out);
    int mode = _setmode(_fileno(out),_O_BINARY);
#endif
    char buf[16384];
    size_t n;
    while ((n=fread(buf,1,sizeof buf,in))) {
        if (fwrite(buf,1,n,out)!=n) break;
    }
    int bad=ferror(in)||ferror(out);
    bad |= fclose(in) != 0;
    bad |= fflush(out) != 0;
#ifdef _WIN32
    if (mode != -1) _setmode(_fileno(out),mode);
#endif
    return bad;
}

static char **args;
static size_t count, capacity;
void driver_arg(const char *s) {
    if (count+1 >= capacity) {
        capacity=capacity ? 2*capacity : 16;
        char **next=b_alloc(capacity, sizeof *next);
        if (count) memcpy(next,args,count*sizeof *next);
        args=next;
    }
    args[count++]=(char *)s;
    args[count]=NULL;
}

#ifdef _WIN32
/* Quote every argument, doubling runs of backslashes at closing quotes
   and before embedded quotes, as required by the Windows CRT. */
static wchar_t *command_line(size_t n) {
    size_t total=1;
    for(size_t i=0;i<n;i++) {
        total+=2*strlen(args[i])+3;
        if(total>262144) return NULL;
    }
    wchar_t *line=b_alloc(total,sizeof *line), *p=line;
    for(size_t i=0;i<n;i++) {
        const wchar_t *s=b_wide(args[i]);
        if(!s) return NULL;
        if(i) *p++=L' ';
        *p++=L'"';
        while(*s) {
            size_t slash=0;
            while(*s==L'\\') { slash++; s++; }
            if(!*s || *s==L'"') slash*=2;
            for(size_t j=0;j<slash;j++) *p++=L'\\';
            if(*s==L'"') *p++=L'\\';
            if(*s) *p++=*s++;
        }
        *p++=L'"';
    }
    *p=0;
    return line;
}
#endif

int32_t driver_exec(const char *output) {
    size_t n=count;
    count=0;
    if (!n || !args[0][0]) return 127;
    fflush(NULL);
#ifdef _WIN32
    STARTUPINFOW si={0};
    PROCESS_INFORMATION pi={0};
    si.cb=sizeof si;
    wchar_t *line=command_line(n);
    if (!line) return 126;
    if (*output) {
        SECURITY_ATTRIBUTES sa={sizeof sa,NULL,TRUE};
        si.dwFlags=STARTF_USESTDHANDLES;
        si.hStdOutput=CreateFileW(b_wide(output),GENERIC_WRITE,FILE_SHARE_READ,&sa,
                                  CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,NULL);
        if (si.hStdOutput==INVALID_HANDLE_VALUE) return 126;
        si.hStdInput=GetStdHandle(STD_INPUT_HANDLE);
        si.hStdError=GetStdHandle(STD_ERROR_HANDLE);
    }
    BOOL ok=CreateProcessW(NULL,line,NULL,NULL,TRUE,0,NULL,NULL,&si,&pi);
    if (*output) CloseHandle(si.hStdOutput);
    if (ok) {
        DWORD status=126;
        CloseHandle(pi.hThread);
        if (WaitForSingleObject(pi.hProcess,INFINITE)==WAIT_OBJECT_0)
            GetExitCodeProcess(pi.hProcess,&status);
        CloseHandle(pi.hProcess);
        return (int32_t)status;
    }
#else
    posix_spawn_file_actions_t actions;
    if (posix_spawn_file_actions_init(&actions)) return 126;
    if (*output && posix_spawn_file_actions_addopen(&actions,STDOUT_FILENO,output,
                                                    O_WRONLY|O_CREAT|O_TRUNC,0600)) {
        posix_spawn_file_actions_destroy(&actions);
        return 126;
    }
    pid_t pid;
    int rc=posix_spawnp(&pid,args[0],&actions,NULL,args,environ);
    posix_spawn_file_actions_destroy(&actions);
    if (!rc) {
        int status;
        while (waitpid(pid,&status,0)<0) if (errno!=EINTR) return 126;
        if (WIFEXITED(status)) return WEXITSTATUS(status);
        if (WIFSIGNALED(status)) return 128+WTERMSIG(status);
        return 126;
    }
#endif
    fprintf(stderr,"cannot start %s\n",args[0]);
    return 127;
}
