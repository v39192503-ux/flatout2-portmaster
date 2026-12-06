// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
#include <cstring>
#include <cmath>
namespace fo2hud {
// Exact current EXE Settings.HUD float2 fields. Gauge/map X stays original.
constexpr uint32_t kMeterY=0x008DC498u, kMapY=0x008DC668u;
constexpr uint32_t kPositionTitleX=0x008DC710u,kPositionValueX=0x008DC718u;
constexpr float kVirtualHeight=480.0f;
constexpr float kMeterTarget=94.0f-kVirtualHeight;
constexpr float kMapTarget=100.0f-kVirtualHeight;
// Position text is RIGHT aligned (flags&3 == 2), unlike lap text.
// Preserve its original text-width allowance and add the requested left margin.
constexpr float kPositionShift=640.0f*56.0f/932.0f;
inline uint32_t bits(float f){uint32_t b;std::memcpy(&b,&f,4);return b;}
inline float value(uint32_t b){float f;std::memcpy(&f,&b,4);return f;}
inline bool originalOffset(uint32_t b){float f=value(b);return std::isfinite(f)&&f>=-480.0f&&f<=-20.0f;}
inline bool originalPosition(uint32_t b){float f=value(b);return std::isfinite(f)&&f>=0.0f&&f<=640.0f;}
struct State {
    bool applied=false;
    uint32_t meterOriginal=0,mapOriginal=0,positionTitleOriginal=0,positionValueOriginal=0;
    uint32_t positionTitleTarget=0,positionValueTarget=0;
    // Caller preflights writable access to all four fields. Guest owner only.
    // Returns 1 applied, 2 restored, 0 unchanged, -1 unexpected values.
    template<class Read,class Write> int update(bool active,Read read,Write write){
        uint32_t meter,map,title,number;
        if(!read(kMeterY,meter)||!read(kMapY,map)||!read(kPositionTitleX,title)||!read(kPositionValueX,number))return -1;
        if(!active){
            if(!applied)return 0;
            // Never undo another component's later write.
            if(meter==bits(kMeterTarget))write(kMeterY,meterOriginal);
            if(map==bits(kMapTarget))write(kMapY,mapOriginal);
            if(title==positionTitleTarget)write(kPositionTitleX,positionTitleOriginal);
            if(number==positionValueTarget)write(kPositionValueX,positionValueOriginal);
            applied=false;return 2;
        }
        if(applied)return meter==bits(kMeterTarget)&&map==bits(kMapTarget)&&
            title==positionTitleTarget&&number==positionValueTarget?0:-1;
        if(!originalOffset(meter)||!originalOffset(map)||!originalPosition(title)||!originalPosition(number))return -1;
        uint32_t titleTarget=bits(value(title)+kPositionShift);
        uint32_t target=bits(value(number)+kPositionShift);
        if(!originalPosition(titleTarget)||!originalPosition(target))return -1;
        meterOriginal=meter;mapOriginal=map;positionTitleOriginal=title;positionValueOriginal=number;
        positionTitleTarget=titleTarget;positionValueTarget=target;
        write(kMeterY,bits(kMeterTarget));write(kMapY,bits(kMapTarget));
        write(kPositionTitleX,positionTitleTarget);write(kPositionValueX,positionValueTarget);
        applied=true;return 1;
    }
};
// DamageOffset anchors portrait, name and health bar. CrashOffset anchors the
// separate hit-award group. Translate both horizontally, retaining bottom Y.
constexpr uint32_t kOpponentX=0x008DC55Cu,kCrashX=0x008DC5B0u;
constexpr float kOpponentTargetX=190.0f;
struct OpponentState {
    bool applied=false;
    uint32_t opponentOriginal=0,crashOriginal=0,crashTarget=0;
    template<class Read,class Write> int update(bool active,Read read,Write write){
        uint32_t opponent,crash;
        if(!read(kOpponentX,opponent)||!read(kCrashX,crash))return -1;
        if(!active){
            if(!applied)return 0;
            if(opponent==bits(kOpponentTargetX))write(kOpponentX,opponentOriginal);
            if(crash==crashTarget)write(kCrashX,crashOriginal);
            applied=false;return 2;
        }
        if(applied)return opponent==bits(kOpponentTargetX)&&crash==crashTarget?0:-1;
        // Loaded Settings.HUD.DamageOffset.X is -5 in the bundled database.
        // Inputs may extend left of the virtual canvas; resulting targets may not.
        auto originalGroupX=[](uint32_t b){float f=value(b);
            return std::isfinite(f)&&f>=-640.0f&&f<=640.0f;};
        if(!originalGroupX(opponent)||!originalGroupX(crash))return -1;
        uint32_t target=bits(value(crash)+kOpponentTargetX-value(opponent));
        if(!originalPosition(target))return -1;
        opponentOriginal=opponent;crashOriginal=crash;crashTarget=target;
        write(kOpponentX,bits(kOpponentTargetX));write(kCrashX,target);
        applied=true;return 1;
    }
};

// Current-EXE event3 is derby; mode10 selects the separate SS meter route.
inline bool singleViewRunning(uint32_t state,uint32_t mode){return state==2&&mode!=10;}
inline bool opponentEvent(uint32_t event){return event==0||event==3;}
constexpr uint32_t kDerbyMeterY=0x008DC764u;
// Derby speed is42 above its parent; keep it below the top timer.
constexpr float kDerbyMeterTarget=140.0f-kVirtualHeight;
struct DerbyState {
    bool applied=false;uint32_t original=0;
    template<class Read,class Write> int update(bool active,Read read,Write write){
        uint32_t current;if(!read(kDerbyMeterY,current))return -1;
        if(!active){if(!applied)return 0;
            if(current==bits(kDerbyMeterTarget))write(kDerbyMeterY,original);
            applied=false;return 2;}
        if(applied)return current==bits(kDerbyMeterTarget)?0:-1;
        if(!originalOffset(current))return -1;
        original=current;write(kDerbyMeterY,bits(kDerbyMeterTarget));applied=true;return 1;
    }
};

// Exact Settings.HUD descriptors and draw operands audited in reports/v066/timer.
constexpr uint32_t kDerbyTimerTitleX=0x008DC798u,kDerbyTimerValueX=0x008DC7A0u;
// The HUD width/640 scale is followed by the presenter's aspect-preserving fit.
// Return zero on unavailable/implausible geometry: retain original coordinates.
inline float derbyTimerShift(float density,uint32_t screenW,uint32_t screenH,
                             uint32_t renderW,uint32_t renderH){
    if(!std::isfinite(density)||density<0.5f||density>8.f||
       screenW<1||screenH<1||screenW>16384||screenH>16384||
       renderW<320||renderH<240||renderW>8192||renderH>8192)return 0.f;
    const double fitted=std::fmin(double(screenW),double(screenH)*renderW/renderH);
    const double shift=2.0*double(density)*640.0/fitted;
    return shift>0.0&&shift<=32.0?float(shift):0.f;
}
struct DerbyTimerState {
    bool applied=false;
    uint32_t titleOriginal=0,valueOriginal=0,titleTarget=0,valueTarget=0;
    template<class Read,class Write> int update(bool active,float shift,Read read,Write write){
        uint32_t title,number;
        if(!read(kDerbyTimerTitleX,title)||!read(kDerbyTimerValueX,number))return -1;
        const bool valid=std::isfinite(shift)&&shift>=-64.f&&shift<=32.f&&shift!=0.f;
        if(!active||!valid){
            if(!applied)return valid||!active?0:-1;
            if(title==titleTarget)write(kDerbyTimerTitleX,titleOriginal);
            if(number==valueTarget)write(kDerbyTimerValueX,valueOriginal);
            applied=false;return 2;
        }
        if(applied&&(title!=titleTarget||number!=valueTarget))return -1;
        const uint32_t originalTitle=applied?titleOriginal:title;
        const uint32_t originalValue=applied?valueOriginal:number;
        auto validX=[](uint32_t b){const float f=value(b);
            return std::isfinite(f)&&f>=-640.f&&f<=0.f;};
        if(!validX(originalTitle)||!validX(originalValue))return -1;
        const uint32_t nextTitle=bits(value(originalTitle)+shift);
        const uint32_t nextValue=bits(value(originalValue)+shift);
        if(!validX(nextTitle)||!validX(nextValue))return -1;
        if(applied&&title==nextTitle&&number==nextValue)return 0;
        titleOriginal=originalTitle;valueOriginal=originalValue;
        titleTarget=nextTitle;valueTarget=nextValue;
        write(kDerbyTimerTitleX,nextTitle);write(kDerbyTimerValueX,nextValue);
        applied=true;return 1;
    }
};

// V068: independent bounded fields. Source draw operands, not display labels.
// Map and charge parents use bottom-relative Y; meter shares ordinary offsets.
constexpr uint32_t kDerbyMapX=0x8DC67C,kDerbyMapY=0x8DC680;
constexpr uint32_t kStuntParentX=0x8DC5BC,kStuntParentY=0x8DC5C0;
constexpr uint32_t kStuntControlsX=0x8DC624;
constexpr uint32_t kStuntThrowLabelY=0x8DC658,kStuntThrowButtonY=0x8DC660;
constexpr uint32_t kStuntThrowLabelX=0x8DC654,kStuntThrowButtonX=0x8DC65C;
// The v0.7.25 Russian screenshot places the combined keycap and caption at
// roughly x=2204 in a 2688-pixel frame. Shift its center to x=1344.
constexpr float kStuntPromptShiftX=-205.f;
struct StuntPromptState {
 bool applied=false; uint32_t original[2]={},target[2]={};
 template<class Read,class Write> int update(bool active,Read read,Write write){
  const uint32_t a[2]={kStuntThrowLabelX,kStuntThrowButtonX};
  uint32_t current[2];for(int i=0;i<2;i++)if(!read(a[i],current[i]))return -1;
  if(!active){if(!applied)return 0;
   for(int i=0;i<2;i++)if(current[i]==target[i])write(a[i],original[i]);
   applied=false;return 2;}
  if(applied)return current[0]==target[0]&&current[1]==target[1]?0:-1;
  uint32_t next[2];for(int i=0;i<2;i++){
   float x=value(current[i]),shifted=x+kStuntPromptShiftX;
   if(!std::isfinite(x)||x< -640.f||x>640.f||shifted< -640.f||shifted>640.f)return -1;
   next[i]=bits(shifted);
  }
  for(int i=0;i<2;i++){original[i]=current[i];target[i]=next[i];write(a[i],next[i]);}
  applied=true;return 1;
 }
};
constexpr uint32_t kStuntLeftX[]={0x8DC740,0x8DC748,0x8DC750,0x8DC758};
constexpr uint32_t kDerbyRemainingX[]={0x8DC788,0x8DC790};
// Event2 takes stunt HUD dispatch at4BA37C; meter is drawn earlier by shared
// 4B9B09 branch. Subtype dispatch changes score content, not these parents.
inline bool stuntEvent(uint32_t event){return event==2;}
inline float androidDpShift(float dp,float density,uint32_t sw,uint32_t sh,uint32_t rw,uint32_t rh){
    if(!std::isfinite(dp)||dp<=0.f||dp>8.f)return 0.f;
    return derbyTimerShift(density,sw,sh,rw,rh)*(dp/2.f);
}
struct FieldState {
 bool applied=false;uint32_t original=0,target=0;
 template<class Read,class Write> int update(bool active,uint32_t address,float next,bool relative,Read read,Write write){
  uint32_t current;if(!read(address,current))return -1;
  bool valid=std::isfinite(next)&&(!relative||(next>0.f&&next<=400.f));
  if(!active||!valid){if(!applied)return active?-1:0;
   if(current==target)write(address,original);applied=false;return 2;}
  if(applied&&current!=target)return -1;
  uint32_t base=applied?original:current;float f=value(base);
  if(!std::isfinite(f)||f< -640.f||f>640.f)return -1;
  float result=relative?f+next:next;
  if(!std::isfinite(result)||result< -640.f||result>640.f)return -1;
  uint32_t b=bits(result);if(applied&&b==current)return 0;
  original=base;target=b;write(address,b);applied=true;return 1;
 }
};


constexpr uint32_t kDerbyMapSizeX=0x8DC684u, kDerbyMapSizeY=0x8DC688u;
constexpr uint32_t kDerbyMapIconSize=0x8DC68Cu;
struct DerbyMapState {
 bool applied=false; uint32_t original[5]={}, target[5]={};
 template<class Read,class Write>
 int update(bool active,float density,uint32_t sw,uint32_t sh,uint32_t rw,uint32_t rh,Read read,Write write){
  const uint32_t addresses[5]={kDerbyMapX,kDerbyMapY,kDerbyMapSizeX,kDerbyMapSizeY,kDerbyMapIconSize};
  uint32_t current[5]; for(int i=0;i<5;i++)if(!read(addresses[i],current[i]))return -1;
  bool geometry=std::isfinite(density)&&density>=0.5f&&density<=8.f&&sw&&sh&&sw<=16384&&sh<=16384&&rw>=320&&rh>=240&&rw<=8192&&rh<=8192;
  if(!active||!geometry){if(!applied)return active?-1:0;
   for(int i=0;i<5;i++)if(current[i]==target[i])write(addresses[i],original[i]);
   applied=false;return 2;}
  if(applied)for(int i=0;i<5;i++)if(current[i]!=target[i])return -1;
  uint32_t base[5]; for(int i=0;i<5;i++)base[i]=applied?original[i]:current[i];
  float width=value(base[2]),height=value(base[3]),icon=value(base[4]);
  if(!std::isfinite(width)||!std::isfinite(height)||!std::isfinite(icon)||width<=0||width>640||height<=0||height>640||icon<=0||icon>128)return -1;
  const double fitW=std::fmin(double(sw),double(sh)*rw/rh), fitH=fitW*rh/rw;
  const float dx=float(1.5*double(density)*640.0/fitW),dy=float(1.5*double(density)*480.0/fitH);
  // Previous candidate pins the top-left corner to (6,-380).
  float next[5]={6.f+width*0.025f-dx,kMapTarget+height*0.025f-dy,width*0.95f,height*0.95f,icon*0.95f};
  for(int i=0;i<5;i++)if(!std::isfinite(value(base[i]))||!std::isfinite(next[i])||next[i]<-640.f||next[i]>640.f)return -1;
  bool changed=!applied;for(int i=0;i<5;i++)if(current[i]!=bits(next[i]))changed=true;
  if(!changed)return 0;
  for(int i=0;i<5;i++){original[i]=base[i];target[i]=bits(next[i]);write(addresses[i],target[i]);}
  applied=true;return 1;
 }
};
}
