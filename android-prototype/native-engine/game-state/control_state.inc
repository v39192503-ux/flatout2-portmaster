// SPDX-License-Identifier: MIT
// Guest reads happen on the owner thread in Present and the tagged Lua callback.
// The Android UI JNI poll reads the published snapshot only.
#include "control_state.h"
#include <jni.h>
static fo2controls::State fo2Controls;
static std::atomic<uint64_t> fo2ControlPhysics{0};
static uint64_t fo2ControlMillis(){
    return uint64_t(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());
}
static bool fo2ReadControlWord(uint32_t address,uint32_t& value){
    if(!memory||!memory->readable(address,4))return false;
    value=read32(address);return true;
}
static void fo2ProfileDeleteMessage(){
    if(!nfsIsGameThread())return;
    bool available=false;
    if(fo2controls::profileDeleteMessage(fo2ReadControlWord,g_esp,available))
        profileDeleteAvailable=available;
}
extern "C" void fo2ControlFrameSnapshot(){
    if(!nfsIsGameThread())return;
    bool countdown=false,paused=false,stunt=false;
    const bool active=fo2controls::driving(fo2ReadControlWord,&countdown,&paused,&stunt);
    const bool frontEnd=fo2controls::frontEnd(fo2ReadControlWord);
    fo2Controls.frame(active,fo2ControlPhysics.load(std::memory_order_relaxed),fo2ControlMillis(),
                      countdown,frontEnd,paused,stunt,profileDeleteAvailable);
}
extern "C" int fo2ControlSnapshot(){return fo2Controls.snapshot(fo2ControlMillis());}
extern "C" int fo2ControlMode(){
    return fo2ControlSnapshot()&fo2controls::kModeMask;
}

extern "C" JNIEXPORT jint JNICALL Java_flatout_com_GameActivity_nativeControlMode(JNIEnv*,jclass){return fo2ControlMode();}
extern "C" JNIEXPORT jint JNICALL Java_flatout_com_GameActivity_nativeControlSnapshot(JNIEnv*,jclass){return fo2ControlSnapshot();}
