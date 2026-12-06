// SPDX-License-Identifier: MIT
#ifndef FO2_CONTROL_STATE_H
#define FO2_CONTROL_STATE_H
#include <atomic>
#include <cstdint>
#include <limits>
namespace fo2controls {
constexpr unsigned kModeMask=3, kStuntFlag=4, kProfileDeleteFlag=8;
// The PC Save.SetSaveDevicePoll stub also backs other no-op Lua bindings.
// Only the two-number message from the private profile script changes the flag.
template<class Read> bool profileDeleteMessage(Read read,uint32_t stack,bool& available) {
    uint32_t lua=0,top=0,base=0,value=0,valueType=0,marker=0,markerType=0;
    if(stack>UINT32_MAX-4||!read(stack+4,lua)||!lua||lua>UINT32_MAX-12||
       !read(lua+8,top)||!read(lua+12,base)||!base||base>UINT32_MAX-16||
       top!=base+16||!read(base,value)||!read(base+4,valueType)||
       !read(base+8,marker)||!read(base+12,markerType)||
       valueType!=3||markerType!=3||marker!=0x4AC9F030u||
       (value!=0&&value!=0x3F800000u)) return false;
    available=value!=0;
    return true;
}
// Read is an owner-thread-only checked uint32 guest read: bool(addr, value&).
enum class InGameMenu { invalid, absent, present };
template<class Read> InGameMenu inGameMenu(Read read,uint32_t flow) {
    uint32_t entries=0,count=0;
    if(!read(flow,entries)||!read(flow+4,count)||count>128||
       (count&&(!entries||entries>UINT32_MAX-count*20))) return InGameMenu::invalid;
    for(uint32_t i=0;i<count;++i){
        uint32_t callback=0,name=0;
        if(!read(entries+i*20,callback)||!read(entries+i*20+12,name)) return InGameMenu::invalid;
        // The game registers ingamemenu at 4935BE/493A94 and removes it at 460100.
        if(callback==0x4955F0||name==0x66FF40) return InGameMenu::present;
    }
    return InGameMenu::absent;
}
// Positive front-end context: state1 is the current EXE's menu branch.
template<class Read> bool frontEnd(Read read) {
    uint32_t flow=0,state=0;
    return read(0x8E8410,flow)&&flow&&flow<=UINT32_MAX-0x458&&
        read(flow+0x458,state)&&state==1&&inGameMenu(read,flow)==InGameMenu::absent;
}
template<class Read> bool driving(Read read,bool* countdown=nullptr,bool* paused=nullptr,bool* stunt=nullptr) {
    if(countdown)*countdown=false;
    if(paused)*paused=false;
    if(stunt)*stunt=false;
    uint32_t flow=0,state=0,raceState=0,player=0,race=0;
    if(!read(0x8E8410,flow)||!flow||flow>UINT32_MAX-0x9B8||
       !read(flow+0x458,state)||state!=2) return false;
    uint32_t event=0;
    if(stunt)*stunt=read(flow+0x4AC,event)&&event==2;
    const auto menu=inGameMenu(read,flow);
    if(paused)*paused=menu==InGameMenu::present;
    if(menu!=InGameMenu::absent||!read(flow+0x91C,raceState)||
       (raceState!=7&&raceState!=8)||!read(0x6B21F8,player)) return false;
    if(!player) {
        uint32_t begin=0,end=0;
        if(!read(flow+0x9B8,race)||!race||race>UINT32_MAX-0x18||
           !read(race+0x14,begin)||!read(race+0x18,end)||!begin||end<begin||
           (end-begin)%4||(end-begin)>16*4) return false;
        for(uint32_t p=begin;p<end;p+=4) {
            uint32_t candidate=0,type=0;
            if(!read(p,candidate))return false;
            if(candidate && candidate<=UINT32_MAX-0x378 && read(candidate+0x36C,type)&&type==1){player=candidate;break;}
        }
    }
    uint32_t inputOff=1,type=0;
    const bool active=player&&player<=UINT32_MAX-0x378&&read(player+0x36C,type)&&type==1&&
        read(player+0x378,inputOff)&&inputOff==0;
    if(countdown)*countdown=active&&raceState==7;
    return active;
}
class State {
    // Single owner writes frame history; JNI reads only this packed atomic.
    std::atomic<uint64_t> published{0};
    uint64_t previousSteps=0;
    unsigned withoutStep=2;
public:
    void frame(bool actualDriving,uint64_t steps,uint64_t millis,bool countdown=false,
               bool actualFrontEnd=false,bool actualPaused=false,bool stunt=false,bool profileDelete=false) {
        withoutStep=steps!=previousSteps?0:(withoutStep<2?withoutStep+1:2);
        previousSteps=steps;
        const unsigned mode=actualPaused?3:actualFrontEnd&&!actualDriving?2:
            (actualDriving&&(countdown||(steps&&withoutStep<2))?1:0);
        published.store((millis<<4)|mode|(stunt?kStuntFlag:0)|
                        (mode==2&&profileDelete?kProfileDeleteFlag:0),std::memory_order_release);
    }
    int snapshot(uint64_t millis) const {
        const uint64_t value=published.load(std::memory_order_acquire), at=value>>4;
        return at&&millis>=at&&millis-at<=500?int(value&(kModeMask|kStuntFlag|kProfileDeleteFlag)):0;
    }
    int poll(uint64_t millis) const {return snapshot(millis)&kModeMask;}
};
}
#endif
