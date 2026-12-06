// SPDX-License-Identifier: MIT
#ifndef FO2_WORKER_LIFECYCLE_H
#define FO2_WORKER_LIFECYCLE_H
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <mutex>
namespace fo2lifecycle {
// Separate from the guest's SPSC render queue. Only checkpoint runs GL callbacks.
class Gate {
    std::mutex mutex;
    std::condition_variable changed;
    std::atomic<bool> slowPath{false};
    bool active=false,wanted=false,parked=false,stopping=false,failed=false;
public:
    void start(){std::lock_guard<std::mutex> lock(mutex);active=true;changed.notify_all();}
    bool pause(unsigned timeoutMs){
        std::unique_lock<std::mutex> lock(mutex);wanted=true;slowPath.store(true,std::memory_order_release);changed.notify_all();
        if(!active)return !stopping&&!failed;
        if(!changed.wait_for(lock,std::chrono::milliseconds(timeoutMs),[&]{return parked||failed||stopping||!active;})){
            failed=true;changed.notify_all();return false;
        }
        return !failed&&!stopping;
    }
    void resume(){std::lock_guard<std::mutex> lock(mutex);wanted=false;changed.notify_all();}
    template<class Detach,class Attach> bool checkpoint(Detach detach,Attach attach){
        // Millions of render commands per second must not acquire a mutex.
        if(!slowPath.load(std::memory_order_acquire))return true;
        std::unique_lock<std::mutex> lock(mutex);
        for(;;){
        if(stopping||failed)return false;
        if(!wanted){slowPath.store(false,std::memory_order_release);return true;}
        lock.unlock();const bool detached=detach();lock.lock();
        if(!detached){failed=true;changed.notify_all();return false;}
        parked=true;changed.notify_all();
        changed.wait(lock,[&]{return !wanted||stopping||failed;});
        if(stopping||failed){parked=false;changed.notify_all();return false;}
        // Clear before attach: a second pause must wait for a fresh detach.
        parked=false;
        lock.unlock();const bool attached=attach();lock.lock();
        if(!attached)failed=true;changed.notify_all();
        // Recheck a pause arriving while attach ran before executing any GL command.
        }
    }
    bool hasFailed(){std::lock_guard<std::mutex> lock(mutex);return failed;}
    bool canDrain(){std::lock_guard<std::mutex> lock(mutex);return !wanted&&!parked&&!failed&&!stopping;}
    void stop(){std::lock_guard<std::mutex> lock(mutex);stopping=true;slowPath.store(true,std::memory_order_release);changed.notify_all();}
};
}
#endif
