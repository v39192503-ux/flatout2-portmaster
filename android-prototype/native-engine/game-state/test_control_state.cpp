// SPDX-License-Identifier: MIT
#include "control_state.h"
#include <cassert>
#include <map>
#include <thread>
#include <cstdio>
extern "C" int run_control_state_tests(){
    std::map<uint32_t,uint32_t> m{{0x8E8410,0x1000},{0x1458,1},{0x191C,8},{0x6B21F8,0x3000},
        {0x1000,0x4000},{0x1004,1},{0x4000,0x495620},{0x400c,0x66ff28},{0x336c,1},{0x3378,0}};
    auto read=[&](uint32_t a,uint32_t& v){auto i=m.find(a);if(i==m.end())return false;v=i->second;return true;};
    using fo2controls::driving;
    using fo2controls::frontEnd;
    assert(frontEnd(read));
    m[0x4000]=0x4955f0;assert(!frontEnd(read));m[0x4000]=0x495620;
    m[0x400c]=0x66ff40;assert(!frontEnd(read));m[0x400c]=0x66ff28;
    m[0x1004]=0;assert(frontEnd(read));m[0x1004]=1;
    m[0x1004]=129;assert(!frontEnd(read));m[0x1004]=1;
    m.erase(0x400c);assert(!frontEnd(read));m[0x400c]=0x66ff28;
    m[0x1000]=0xfffffff0;assert(!frontEnd(read));m[0x1000]=0x4000;
    for(uint32_t state:{0u,2u,3u,0xffffffffu}){m[0x1458]=state;assert(!frontEnd(read));}
    m[0x1458]=1;
    assert(!driving(read));m[0x1458]=2;assert(driving(read));assert(!frontEnd(read));
    bool paused=false;
    m[0x4000]=0x4955f0;assert(!driving(read,nullptr,&paused)&&paused);m[0x4000]=0x495620;
    m[0x400c]=0x66ff40;assert(!driving(read,nullptr,&paused)&&paused);m[0x400c]=0x66ff28;
    assert(driving(read,nullptr,&paused)&&!paused);
    bool stunt=false;
    for(uint32_t event:{0u,1u,2u,3u,8u}){
        m[0x14ac]=event;
        assert(driving(read,nullptr,&paused,&stunt)&&!paused&&stunt==(event==2));
    }
    m[0x14ac]=2;m[0x4000]=0x4955f0;
    assert(!driving(read,nullptr,&paused,&stunt)&&paused&&stunt);
    m[0x4000]=0x495620;m[0x1458]=1;
    assert(!driving(read,nullptr,&paused,&stunt)&&!paused&&!stunt);
    m[0x1458]=2;m.erase(0x14ac);
    assert(driving(read,nullptr,&paused,&stunt)&&!stunt);
    bool countdown=true;
    m[0x191c]=7;assert(driving(read,&countdown)&&countdown);
    m[0x3378]=1;assert(!driving(read,&countdown)&&!countdown);m[0x3378]=0;
    m[0x4000]=0x4955f0;assert(!driving(read,&countdown)&&!countdown);m[0x4000]=0x495620;
    for(uint32_t stage:{0u,1u,2u,3u,4u,5u,6u,9u,10u,11u,0xffffffffu}){
        m[0x191c]=stage;assert(!driving(read,&countdown)&&!countdown);
    }
    m[0x191c]=8;assert(driving(read,&countdown)&&!countdown);
    m[0x191c]=9;assert(!driving(read));m[0x191c]=8;
    m[0x3378]=1;assert(!driving(read));m[0x3378]=0;
    m[0x1004]=129;assert(!driving(read,nullptr,&paused)&&!paused);m[0x1004]=1;
    m[0x6b21f8]=0;m[0x19b8]=0x5000;m[0x5014]=0x6000;m[0x5018]=0x6004;m[0x6000]=0x3000;
    assert(driving(read));m[0x5018]=0x6005;assert(!driving(read));m[0x5018]=0x6004;
    m.erase(0x3378);assert(!driving(read));m[0x3378]=0;
    m[0x8e8410]=0xfffffff0;assert(!driving(read));m[0x8e8410]=0x1000;
    fo2controls::State s;assert(s.poll(1000)==0);
    s.frame(true,1,1000);assert(s.poll(1001)==1);
    s.frame(false,2,1010);assert(s.poll(1010)==0); // actual menu despite active physics
    s.frame(true,3,1020);assert(s.poll(1020)==1); // resume
    s.frame(true,3,1030);assert(s.poll(1030)==1);
    s.frame(true,3,1040);assert(s.poll(1040)==0); // pause with stale raceState
    s.frame(true,4,1050);assert(s.poll(1050)==1);
    assert(s.poll(1551)==0);assert(s.poll(1049)==0); // stale / bad clock
    s.frame(false,5,1060);assert(s.poll(1060)==0); // race exit
    fo2controls::State start;
    start.frame(true,0,1000,true);assert(start.poll(1000)==1); // countdown before physics
    for(uint64_t at=1010;at<=1100;at+=10){start.frame(true,0,at,true);assert(start.poll(at)==1);}
    start.frame(false,0,1110,true);assert(start.poll(1110)==0); // explicit pause always wins
    start.frame(true,0,1120,true);assert(start.poll(1120)==1);
    start.frame(true,1,1130,false);assert(start.poll(1130)==1); // countdown -> race retains mode
    start.frame(true,1,1140,false);assert(start.poll(1140)==1);
    start.frame(true,1,1150,false);assert(start.poll(1150)==0); // racing still requires physics
    assert(start.poll(1651)==0);
    fo2controls::State menu;
    assert(menu.poll(1000)==0);
    menu.frame(false,100,1000,false,true);assert(menu.poll(1000)==2);
    assert(menu.poll(1500)==2);assert(menu.poll(1501)==0);assert(menu.poll(999)==0);
    menu.frame(false,100,1010,false,false);assert(menu.poll(1010)==0); // transition/unknown
    menu.frame(true,101,1020,false,false);assert(menu.poll(1020)==1); // race
    menu.frame(false,101,1030,false,false,true);assert(menu.poll(1030)==3); // race pause confirmed
    assert(menu.poll(1531)==0); // expired pause acknowledgement cannot resume a race
    menu.frame(false,101,1040,false,true);assert(menu.poll(1040)==2); // return to front end
    menu.frame(true,102,1050,false,true);assert(menu.poll(1050)==1); // conflict keeps Pause
    fo2controls::State event;
    event.frame(true,110,2000,false,false,false,true);
    assert(event.snapshot(2000)==5&&event.poll(2000)==1);
    event.frame(false,110,2010,false,false,true,true);
    assert(event.snapshot(2010)==7&&event.poll(2010)==3);
    assert(event.snapshot(2510)==7&&event.snapshot(2511)==0);
    event.frame(false,110,2020,false,true);
    assert(event.snapshot(2020)==2);
    event.frame(false,110,2030,false,true,false,false,true);
    assert(event.snapshot(2030)==10&&event.poll(2030)==2);
    assert(event.snapshot(2531)==0);
    event.frame(false,110,2040,false,true,true,false,true);
    assert(event.snapshot(2040)==3);
    m[0x7004]=0x7100;m[0x7108]=0x7210;m[0x710c]=0x7200;
    m[0x7200]=0x3f800000;m[0x7204]=3;m[0x7208]=0x4ac9f030;m[0x720c]=3;
    bool deleteAvailable=false;
    assert(fo2controls::profileDeleteMessage(read,0x7000,deleteAvailable)&&deleteAvailable);
    m[0x7200]=0;assert(fo2controls::profileDeleteMessage(read,0x7000,deleteAvailable)&&!deleteAvailable);
    m[0x7208]=0;assert(!fo2controls::profileDeleteMessage(read,0x7000,deleteAvailable));
    m[0x7208]=0x4ac9f030;m[0x720c]=1;
    assert(!fo2controls::profileDeleteMessage(read,0x7000,deleteAvailable));
    m[0x720c]=3;m[0x7108]=0x7208;
    assert(!fo2controls::profileDeleteMessage(read,0x7000,deleteAvailable));
    assert(!fo2controls::profileDeleteMessage(read,0xffffffffu,deleteAvailable));
    std::atomic<bool> done{false};
    std::thread ui([&]{while(!done.load()){int v=s.poll(2000);assert(v>=0&&v<=3);}});
    for(uint64_t i=1;i<=100000;i++)s.frame(i%4==1,i,2000,false,i%4==2,i%4==3);
    done=true;ui.join();
    std::puts("PASS control snapshot, profile availability, message guards, countdown, transition and staleness");
    return 0;
}
