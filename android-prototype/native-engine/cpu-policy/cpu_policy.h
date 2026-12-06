#pragma once
#include <sched.h>
#include <dirent.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <cstdlib>
namespace fo2cpu {
// Strict bounded list/range parser. No shell or command execution is involved.
inline bool parse(const char* text, cpu_set_t& out) {
    CPU_ZERO(&out);
    if (!text || !*text || std::strlen(text)>2048) return false;
    const char* p=text;
    while (*p) {
        if (*p<'0'||*p>'9') return false;
        unsigned first=0,last=0;
        do { first=first*10+unsigned(*p++-'0'); if(first>=CPU_SETSIZE) return false; } while(*p>='0'&&*p<='9');
        last=first;
        if(*p=='-') { ++p; if(*p<'0'||*p>'9') return false;last=0;
            do { last=last*10+unsigned(*p++-'0');if(last>=CPU_SETSIZE) return false; } while(*p>='0'&&*p<='9');
            if(last<first) return false;
        }
        for(unsigned i=first;i<=last;++i) { if(CPU_ISSET(i,&out)) return false;CPU_SET(i,&out); }
        if(!*p) return true;
        if(*p++!=',' || !*p) return false;
    }
    return false;
}
inline bool choose(const char* text,const cpu_set_t& available,cpu_set_t& requested) {
    if(text) { if(!parse(text,requested)) return false; }
    else { requested=available; }
    bool any=false;
    for(int i=0;i<CPU_SETSIZE;++i) if(CPU_ISSET(i,&requested)) {any=true;if(!CPU_ISSET(i,&available)) return false;}
    return any;
}
inline bool apply(const char* text) {
    if(!text || std::strcmp(text,"auto")==0) {return true;}
    cpu_set_t available,requested;
    if(sched_getaffinity(0,sizeof(available),&available)!=0) {std::fprintf(stderr,"[FlatOut2] Cannot read CPU availability errno=%d\n",errno);return false;}
    if(!choose(text,available,requested)) {std::fprintf(stderr,"[FlatOut2] CPU selection invalid or unavailable: %s\n",text?text:"default");return false;}
    DIR* tasks=opendir("/proc/self/task");if(!tasks) return false;
    bool ok=true;dirent* entry;
    // Numeric entries are exclusively this process's thread IDs. No other PID traversal.
    while((entry=readdir(tasks))) {
        char* end=nullptr;long tid=std::strtol(entry->d_name,&end,10);if(!end||*end||tid<=0) continue;
        if(sched_setaffinity(static_cast<pid_t>(tid),sizeof(requested),&requested)!=0 && errno!=ESRCH) {
            std::fprintf(stderr,"[FlatOut2] CPU affinity failed tid=%ld errno=%d\n",tid,errno);ok=false;
        } else {
            cpu_set_t actual;
            if(sched_getaffinity(static_cast<pid_t>(tid),sizeof(actual),&actual)!=0) {if(errno!=ESRCH) ok=false;}
            else if(std::memcmp(&actual,&requested,sizeof(actual))!=0) {std::fprintf(stderr,"[FlatOut2] CPU mask mismatch tid=%ld\n",tid);ok=false;}
        }
    }
    closedir(tasks);
    return ok;
}
}
