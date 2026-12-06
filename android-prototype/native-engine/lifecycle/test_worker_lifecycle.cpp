// SPDX-License-Identifier: MIT
#include "worker_lifecycle.h"
#include <atomic>
#include <thread>
#include <cassert>
#include <cstdio>
using fo2lifecycle::Gate;
static void until(const std::atomic<unsigned>& value,unsigned target){
    const auto end=std::chrono::steady_clock::now()+std::chrono::seconds(2);
    while(value.load()<target){assert(std::chrono::steady_clock::now()<end);std::this_thread::yield();}
}
extern "C" int run_worker_lifecycle_tests(){
    Gate g;std::atomic<unsigned> draws{0},detaches{0},attaches{0};std::atomic<bool> bound{false};
    g.start();
    std::thread worker([&]{
        const auto owner=std::this_thread::get_id();bound=true;
        while(g.checkpoint([&]{assert(owner==std::this_thread::get_id());assert(bound.exchange(false));++detaches;return true;},
                           [&]{assert(owner==std::this_thread::get_id());assert(!bound.exchange(true));++attaches;return true;})){
            assert(bound);++draws;std::this_thread::yield();
        }
    });
    until(draws,10);
    for(unsigned i=1;i<=100;++i){
        assert(g.pause(1000));assert(!bound);assert(!g.canDrain());
        const unsigned held=draws;std::this_thread::sleep_for(std::chrono::milliseconds(1));assert(draws==held);
        // Repeated pause while already parked does not run another detach.
        assert(g.pause(1000));assert(detaches==i);
        g.resume();until(attaches,i);until(draws,held+1);
    }
    assert(g.pause(1000));g.stop();worker.join();assert(!bound);assert(!g.hasFailed());
    // Pause before the render worker exists is retained for its first checkpoint.
    Gate early;assert(early.pause(10));early.start();std::atomic<unsigned> parked{0};
    std::thread startup([&]{assert(!early.checkpoint([&]{++parked;return true;},[]{assert(false);return true;}));});
    until(parked,1);early.stop();startup.join();
    // Detach failure and missing owner acknowledgement fail closed and wake waiters.
    Gate bad;bad.start();std::thread fail([&]{while(bad.canDrain())std::this_thread::yield();assert(!bad.checkpoint([]{return false;},[]{assert(false);return true;}));});
    assert(!bad.pause(1000));fail.join();assert(bad.hasFailed());
    Gate timeout;timeout.start();assert(!timeout.pause(1));assert(timeout.hasFailed());timeout.stop();
    // Rebind failure never permits another command.
    Gate lost;lost.start();std::atomic<unsigned> lostDetached{0};
    std::thread loss([&]{while(lost.canDrain())std::this_thread::yield();assert(!lost.checkpoint([&]{++lostDetached;return true;},[]{return false;}));});
    assert(lost.pause(1000));lost.resume();loss.join();assert(lost.hasFailed());
    // Pause arriving during attachment must await a second detach, not stale acknowledgement.
    Gate race;race.start();std::atomic<unsigned> phase{0},raceDetach{0};std::atomic<bool> finishAttach{false};
    std::thread rapid([&]{while(race.canDrain())std::this_thread::yield();assert(!race.checkpoint([&]{++raceDetach;return true;},[&]{phase=1;while(!finishAttach)std::this_thread::yield();return true;}));});
    assert(race.pause(1000));race.resume();until(phase,1);
    std::atomic<bool> secondDone{false};std::thread second([&]{assert(race.pause(1000));secondDone=true;});
    std::this_thread::sleep_for(std::chrono::milliseconds(5));assert(!secondDone);finishAttach=true;
    second.join();assert(raceDetach==2);race.stop();rapid.join();
    std::puts("PASS100 pause/resume cycles, owner-only callbacks, no background commands, repeated/early pause, normal parked stop, timeout, detach/rebind loss, pause-during-attach race");return 0;
}
