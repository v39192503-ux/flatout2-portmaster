#include "cpu_policy.h"
#include <pthread.h>
#include <atomic>
#include <initializer_list>
static int assertions=0;
#define CHECK(x) do {++assertions;if(!(x)){printf("FAIL line %d: %s\n",__LINE__,#x);return 1;}} while(0)
static cpu_set_t expected;
static std::atomic<int> go(0);
static bool matches(){cpu_set_t now;return sched_getaffinity(0,sizeof(now),&now)==0 && memcmp(&now,&expected,sizeof(now))==0;}
static void* existing(void*) {while(!go.load())usleep(1000);return reinterpret_cast<void*>(matches()?1:0);}
static void* inherited(void*) {return reinterpret_cast<void*>(matches()?1:0);}
int main(){
 cpu_set_t m;CHECK(fo2cpu::parse("0,2-4,8",m));CHECK(CPU_ISSET(8,&m));CHECK(!CPU_ISSET(1,&m));
 for(const char* bad:{"", "1,", ",1", "1,,2", "-1", "2-1", "1,1", "0-2,2", "1024", "99999999999999999999", "0;id", "0\n", "auto", "0-"})CHECK(!fo2cpu::parse(bad,m));
 cpu_set_t before,after;CHECK(sched_getaffinity(0,sizeof(before),&before)==0);CHECK(fo2cpu::apply(nullptr));CHECK(sched_getaffinity(0,sizeof(after),&after)==0);CHECK(memcmp(&before,&after,sizeof(before))==0);CHECK(fo2cpu::apply("auto"));CHECK(sched_getaffinity(0,sizeof(after),&after)==0);CHECK(memcmp(&before,&after,sizeof(before))==0);
 int first=-1,second=-1;for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&before)){if(first<0)first=i;else if(second<0)second=i;}
 CHECK(first>=0 && second>=0);CPU_ZERO(&expected);CPU_SET(first,&expected);CPU_SET(second,&expected);
 cpu_set_t only;CPU_ZERO(&only);CPU_SET(first,&only);CHECK(!fo2cpu::choose("1023",only,m));
 char selected[64];snprintf(selected,sizeof(selected),"%d,%d",first,second);
 pthread_t old;CHECK(pthread_create(&old,nullptr,existing,nullptr)==0);CHECK(fo2cpu::apply(selected));go=1;void* result=nullptr;CHECK(pthread_join(old,&result)==0);CHECK(result==reinterpret_cast<void*>(1));CHECK(matches());
 pthread_t newer;CHECK(pthread_create(&newer,nullptr,inherited,nullptr)==0);CHECK(pthread_join(newer,&result)==0);CHECK(result==reinterpret_cast<void*>(1));
 printf("PASS assertions=%d automatic_unchanged=1 manual_self=1 existing_thread=1 future_inheritance=1 selected=%s CPU_SETSIZE=%d pid=%ld\n",assertions,selected,CPU_SETSIZE,(long)getpid());return 0;
}
