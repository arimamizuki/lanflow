/* Directory listings and byte streams for the native driver. No TOML, package
   policy or cache decisions are made here. Each name is one UTF-8 line. */
#ifndef _WIN32
#include <dirent.h>
#endif

int32_t driver_mkdir(const char *name) {
    if (driver_kind(name)==2) return 0;
#ifdef _WIN32
    return CreateDirectoryW(b_wide(name), NULL) ? 0 : 1;
#else
    return !!mkdir(name,0700);
#endif
}

static int name_order(const void *a,const void *b) {
    return strcmp(*(const char *const *)a,*(const char *const *)b);
}
const char *driver_list(const char *root) {
    size_t n=0, capacity=16, bytes=1;
    const char **names=b_alloc(capacity,sizeof *names);
    int bad=0;
#ifdef _WIN32
    char *glob=b_alloc(strlen(root)+3,1);
    sprintf(glob,"%s/*",root);
    WIN32_FIND_DATAW info;
    HANDLE search=FindFirstFileW(b_wide(glob),&info);
    if (search==INVALID_HANDLE_VALUE) return NULL;
    do {
        const char *name=b_utf8(info.cFileName).s;
        if (info.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT) { bad=1; break; }
#else
    DIR *search=opendir(root);
    if(!search) return NULL;
    struct dirent *item;
    while(1) {
        errno=0;
        item=readdir(search);
        if(!item) { if (errno) bad=1; break; }
        char *name=b_alloc(strlen(item->d_name)+1,1);
        strcpy(name,item->d_name);
        struct stat st;
        if(fstatat(dirfd(search),name,&st,AT_SYMLINK_NOFOLLOW) || S_ISLNK(st.st_mode)) { bad=1; break; }
#endif
        if(!strcmp(name,".") || !strcmp(name,"..")) continue;
        if(strchr(name,'\n') || strchr(name,'\r')) { bad=1; break; }
        if(n==capacity) {
            capacity*=2;
            const char **next=b_alloc(capacity,sizeof *next);
            memcpy(next,names,n*sizeof *next);
            names=next;
        }
        names[n++]=name;
        bytes+=strlen(name)+1;
#ifdef _WIN32
    } while(FindNextFileW(search,&info));
    if (GetLastError()!=ERROR_NO_MORE_FILES) bad=1;
    FindClose(search);
#else
    }
    closedir(search);
#endif
    if (bad || bytes>INT_MAX) return NULL;
    qsort(names,n,sizeof *names,name_order);
    char *out=b_alloc(bytes,1), *p=out;
    for(size_t i=0;i<n;i++){
        size_t len=strlen(names[i]);
        memcpy(p,names[i],len);
        p+=len;
        *p++='\n';
    }
    return out;
}

/* A nonempty label appends the exact NUL-delimited byte record used by
   PackageGraph. Empty label copies an artifact to a private staging file. */
int32_t driver_transfer(const char *src,const char *dest,const char *label) {
    FILE *in=b_open_file(bt(src),0);
    if (!in) return 1;
#ifdef _WIN32
    FILE *out=_wfopen(b_wide(dest),*label?L"ab":L"wb");
#else
    FILE *out=fopen(dest,*label?"ab":"wb");
#endif
    if(!out) { fclose(in); return 1; }
    if(*label) fwrite(label,1,strlen(label)+1,out);
    char buf[65536];
    size_t n;
    while ((n=fread(buf,1,sizeof buf,in))) {
        if(fwrite(buf,1,n,out)!=n) break;
    }
    if(*label) fputc(0,out);
    int bad=ferror(in)||ferror(out);
    bad|=fclose(in)!=0;
    bad|=fclose(out)!=0;
#ifndef _WIN32
    if(!bad && !*label && chmod(dest,0700)) bad=1;
#endif
    return bad;
}
