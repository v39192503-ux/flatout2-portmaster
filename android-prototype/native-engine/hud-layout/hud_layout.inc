// SPDX-License-Identifier: MIT
// Include once in guest_runtime.cpp after read32/write32, before recomp_hook.
#include "hud_layout.h"
#if defined(__ANDROID__) && defined(FO2_ANDROID_SDL)
#include <SDL2/SDL.h>
#endif
static fo2hud::State fo2HudLayout;
static fo2hud::DerbyMapState fo2DerbyMapLayout;
static fo2hud::FieldState fo2ExtraFields[14];
static fo2hud::OpponentState fo2OpponentLayout;
static fo2hud::DerbyState fo2DerbyLayout;
static fo2hud::DerbyTimerState fo2DerbyTimerLayout;
static fo2hud::StuntPromptState fo2StuntPromptLayout;
extern "C" void fo2HudLayoutSnapshot(){
#if defined(__ANDROID__) && defined(FO2_ANDROID_SDL)
    if(!nfsIsGameThread()||!memory)return;
    if(!memory->readable(0x8DA610u,4)||read32(0x8DA610u)!=1)return;
    if(!memory->writable(fo2hud::kMeterY,4)||!memory->writable(fo2hud::kMapY,4)||
        !memory->writable(fo2hud::kPositionTitleX,4)||!memory->writable(fo2hud::kPositionValueX,4))return;
    const char* option=std::getenv("FO2_TOUCH_HUD");
    bool active=!option||option[0]!='0';
    uint32_t gf=memory->readable(0x8E8410u,4)?read32(0x8E8410u):0;
    active=active&&gf&&gf<=0xFFFFF000u&&memory->readable(gf+0x458u,4)&&
        memory->readable(gf+0x464u,4)&&memory->readable(gf+0x4ACu,4)&&
        fo2hud::singleViewRunning(read32(gf+0x458u),read32(gf+0x464u));
    uint32_t event=active?read32(gf+0x4ACu):0xFFFFFFFFu;
    // Independent preflight keeps existing meter/map behavior available if an
    // unexpected opponent field is rejected. All access stays on guest owner.
    if(memory->writable(fo2hud::kOpponentX,4)&&memory->writable(fo2hud::kCrashX,4)){
        int group=fo2OpponentLayout.update(active&&fo2hud::opponentEvent(event),[](uint32_t a,uint32_t& v){
            if(!memory->readable(a,4))return false;v=read32(a);return true;
        },[](uint32_t a,uint32_t v){write32(a,v);});
        if(group==1)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD",
            "opponent/hit group X: %.2f -> %.2f, crashX %.2f -> %.2f; bottom Y retained",
            fo2hud::value(fo2OpponentLayout.opponentOriginal),fo2hud::kOpponentTargetX,
            fo2hud::value(fo2OpponentLayout.crashOriginal),fo2hud::value(fo2OpponentLayout.crashTarget));
        else if(group==2)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD","original opponent/hit offsets restored");
        else if(group<0){static bool told=false;if(!told){told=true;
            NFS_RUNTIME_LOG(ANDROID_LOG_WARN,"FO2HUD","opponent/hit offsets rejected; unchanged");}}
    }
    if(memory->writable(fo2hud::kDerbyMeterY,4)){
        int derby=fo2DerbyLayout.update(active&&event==3,[](uint32_t a,uint32_t& v){
            if(!memory->readable(a,4))return false;v=read32(a);return true;
        },[](uint32_t a,uint32_t v){write32(a,v);});
        if(derby==1)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD",
            "derby meter group Y %.2f -> %.2f; original right-relative X retained",
            fo2hud::value(fo2DerbyLayout.original),fo2hud::kDerbyMeterTarget);
        else if(derby==2)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD","original derby meter offset restored");
        else if(derby<0){static bool told=false;if(!told){told=true;
            NFS_RUNTIME_LOG(ANDROID_LOG_WARN,"FO2HUD","derby meter offset rejected; unchanged");}}
    }
    if(memory->writable(fo2hud::kDerbyTimerTitleX,4)&&memory->writable(fo2hud::kDerbyTimerValueX,4)){
        float shift=0.f;
        const char* densityText=std::getenv("FO2_UI_DENSITY");
        char* end=nullptr;
        float density=densityText?std::strtof(densityText,&end):0.f;
        // SDL's Android drawable size is cached window geometry; no context is
        // moved onto this guest thread. No focused window means no guessed shift.
        SDL_Window* window=SDL_GetKeyboardFocus();
        int width=0,height=0;
        if(window)SDL_GetWindowSizeInPixels(window,&width,&height);
        if(densityText&&end!=densityText&&end&&*end=='\0'&&width>0&&height>0)
            shift=fo2hud::derbyTimerShift(density,uint32_t(width),uint32_t(height),
                                        renderWidth.load(),renderHeight.load());
        if(shift>0.f) shift=shift*1.5f-20.f; // retain earlier 3dp, then move left 20 virtual units
        int timer=fo2DerbyTimerLayout.update(active&&event==3,shift,[](uint32_t a,uint32_t& v){
            if(!memory->readable(a,4))return false;v=read32(a);return true;
        },[](uint32_t a,uint32_t v){write32(a,v);});
        if(timer==1)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD",
            "derby timer title/value X shifted left 20 virtual units plus 3 Android dp (density %.4f, drawable %dx%d, virtual delta %.6f)",
            density,width,height,shift);
        else if(timer==2)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD","original derby timer X restored");
        else if(timer<0){static bool told=false;if(!told){told=true;
            NFS_RUNTIME_LOG(ANDROID_LOG_WARN,"FO2HUD","derby timer geometry/offsets rejected; original fallback");}}
    }
    // Release shared meter before ordinary State captures a new baseline.
    if(!(active&&fo2hud::stuntEvent(event))&&memory->writable(fo2hud::kMeterY,4))
        fo2ExtraFields[4].update(false,fo2hud::kMeterY,fo2hud::kMeterTarget,false,
            [](uint32_t a,uint32_t& v){if(!memory->readable(a,4))return false;v=read32(a);return true;},
            [](uint32_t a,uint32_t v){write32(a,v);});
    int changed=fo2HudLayout.update(active&&event==0,[](uint32_t a,uint32_t& v){
        if(!memory->readable(a,4))return false;v=read32(a);return true;
    },[](uint32_t a,uint32_t v){write32(a,v);});
    if(changed==1)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD",
        "real HUD offsets: meterY %.2f -> %.2f, mapY %.2f -> %.2f, positionTitleX %.2f -> %.2f, positionValueX %.2f -> %.2f (virtual 640x480)",
        fo2hud::value(fo2HudLayout.meterOriginal),fo2hud::kMeterTarget,
        fo2hud::value(fo2HudLayout.mapOriginal),fo2hud::kMapTarget,
        fo2hud::value(fo2HudLayout.positionTitleOriginal),fo2hud::value(fo2HudLayout.positionTitleTarget),
        fo2hud::value(fo2HudLayout.positionValueOriginal),fo2hud::value(fo2HudLayout.positionValueTarget));
    else if(changed==2)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD","original HUD offsets restored outside ordinary single-view race");
    else if(changed<0){static bool told=false;if(!told){told=true;
        NFS_RUNTIME_LOG(ANDROID_LOG_WARN,"FO2HUD","HUD offsets rejected: unavailable or outside audited range; coordinates left unchanged");}}
    float dp=0.f;
    const char* dt=std::getenv("FO2_UI_DENSITY");char* ep=nullptr;
    float den=dt?std::strtof(dt,&ep):0.f;int pw=0,ph=0;
    SDL_Window* win=SDL_GetKeyboardFocus();if(win)SDL_GetWindowSizeInPixels(win,&pw,&ph);
    if(!(dt&&ep!=dt&&ep&&*ep=='\0'&&pw>0&&ph>0))den=0.f;
    if(den>0.f)
        dp=fo2hud::androidDpShift(1.f,den,uint32_t(pw),uint32_t(ph),renderWidth.load(),renderHeight.load());
    auto r=[](uint32_t a,uint32_t& v){if(!memory->readable(a,4))return false;v=read32(a);return true;};
    auto w=[](uint32_t a,uint32_t v){write32(a,v);};
    auto field=[&](int i,bool enabled,uint32_t a,float target,bool relative){
        if(!memory->writable(a,4))return;
        const int result=fo2ExtraFields[i].update(enabled,a,target,relative,r,w);
        if(result==1)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD",
            "event %u field %08x %.4f -> %.4f (virtual coordinates)",event,a,
            fo2hud::value(fo2ExtraFields[i].original),fo2hud::value(fo2ExtraFields[i].target));
        else if(result<0){static bool told[14]={};if(!told[i]){told[i]=true;
            NFS_RUNTIME_LOG(ANDROID_LOG_WARN,"FO2HUD","extra HUD field %08x rejected; no forced write",a);}}
    };
    const bool stunt=active&&fo2hud::stuntEvent(event);
    if(memory->writable(0x8DC67Cu,4)&&memory->writable(0x8DC680u,4)&&
       memory->writable(0x8DC684u,4)&&memory->writable(0x8DC688u,4)&&memory->writable(0x8DC68Cu,4))
        fo2DerbyMapLayout.update(active&&event==3,den,uint32_t(pw),uint32_t(ph),renderWidth.load(),renderHeight.load(),r,w);
    field(2,stunt,fo2hud::kStuntParentX,6.f,false);
    field(3,stunt,fo2hud::kStuntParentY,fo2hud::kMapTarget,false);
    if(stunt)field(4,true,fo2hud::kMeterY,fo2hud::kMeterTarget,false);
    for(int i=0;i<4;i++)field(5+i,stunt,fo2hud::kStuntLeftX[i],dp>0.f?dp*3.f+36.5f:0.f,true);
    field(9,stunt,fo2hud::kStuntControlsX,dp*3.f,true);
    field(12,stunt,fo2hud::kStuntThrowLabelY,320.f,true);
    field(13,stunt,fo2hud::kStuntThrowButtonY,320.f,true);
    if(memory->writable(fo2hud::kStuntThrowLabelX,4)&&memory->writable(fo2hud::kStuntThrowButtonX,4)){
        int result=fo2StuntPromptLayout.update(stunt,r,w);
        if(result==1)NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"FO2HUD","Stunt Throw/Nudge keycap and caption shifted left 205 virtual units");
        else if(result<0){static bool told=false;if(!told){told=true;
            NFS_RUNTIME_LOG(ANDROID_LOG_WARN,"FO2HUD","Stunt prompt X offsets rejected; no forced write");}}
    }
    for(int i=0;i<2;i++)field(10+i,active&&event==3,fo2hud::kDerbyRemainingX[i],dp,true);

#endif
}
