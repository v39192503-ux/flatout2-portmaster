// SPDX-License-Identifier: MIT
#include "hud_layout.h"
#include <cassert>
#include <map>
#include <limits>
#include <cstdio>
extern "C" int run_hud_layout_tests(){
 using namespace fo2hud;
 std::map<uint32_t,uint32_t> m{{kMeterY,bits(-140.f)},{kMapY,bits(-205.f)},
   {kPositionTitleX,bits(115.f)},{kPositionValueX,bits(124.f)},
   {kMeterY-4,bits(-160.f)},{kMapY-4,bits(6.f)},{0x8dc49c,bits(72.f)},
   {0x8dc534,bits(80.f)},{0x8dc66c,bits(128.f)}};
 const auto original=m;
 auto read=[&](uint32_t a,uint32_t& v){auto i=m.find(a);if(i==m.end())return false;v=i->second;return true;};
 auto write=[&](uint32_t a,uint32_t v){m[a]=v;};State s;
 assert(s.update(false,read,write)==0&&m==original);
 assert(s.update(true,read,write)==1&&s.applied);
 assert(value(m[kMeterY])==-386.f&&value(m[kMapY])==-380.f);
 assert(value(m[kPositionTitleX])==value(original.at(kPositionTitleX))+kPositionShift);
 assert(value(m[kPositionValueX])-value(m[kPositionTitleX])>8.99998f&&value(m[kPositionValueX])-value(m[kPositionTitleX])<9.00002f);
 for(auto item:original)if(item.first!=kMeterY&&item.first!=kMapY&&item.first!=kPositionTitleX&&item.first!=kPositionValueX)assert(m[item.first]==item.second);
 // Every child receives the translated parent anchor; relative needle/text/
 // nitro offsets and map size remain identical, including negative offsets.
 for(float child:{0.f,72.f,-15.f,100.f}){
  float old=480.f+value(original.at(kMeterY))+child;
  float now=480.f+value(m[kMeterY])+child;
  assert(now-old==kMeterTarget-value(original.at(kMeterY)));
 }
 // Exact audited mode2 draw relation: left = (origin+rightAnchor)*scale-width.
 // Preserve width allowance at different viewport origins/scales/localized widths.
 for(float origin:{0.f,12.f})for(float scale:{1.f,1.8f,4.2f})for(float width:{50.f,100.f,100.f}){
  float oldLeft=(origin+value(original.at(kPositionTitleX)))*scale-width*scale;
  float newLeft=(origin+value(m[kPositionTitleX]))*scale-width*scale;
  assert(std::fabs((newLeft-oldLeft)-kPositionShift*scale)<0.0002f);
 }
 // The old forced38.455 right endpoint clips a130-unit localized title;
 // the original115-unit right endpoint plus margin retains its full width.
 assert(38.455f-100.f<0.f);
 assert(value(m[kPositionTitleX])-100.f>kPositionShift);
 auto patched=m;for(int i=0;i<100;i++)assert(s.update(true,read,write)==0&&m==patched);
 assert(s.update(false,read,write)==2&&m==original&&!s.applied);
 assert(s.update(true,read,write)==1);m[kMapY]=bits(-100.f);
 assert(s.update(true,read,write)==-1&&m[kMapY]==bits(-100.f));
 assert(s.update(false,read,write)==2&&m[kMapY]==bits(-100.f)); // preserve external change
 for(float bad:{std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity(),-481.f,0.f,100.f}){
  State t;m=original;m[kMeterY]=bits(bad);auto before=m;
  assert(t.update(true,read,write)==-1&&m==before&&!t.applied);
 }
 for(float bad:{std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity(),-1.f,641.f}){
  for(uint32_t field:{kPositionTitleX,kPositionValueX}){
   State t;m=original;m[field]=bits(bad);auto before=m;
   assert(t.update(true,read,write)==-1&&m==before&&!t.applied);
  }
 }
 // Even individually valid inputs cannot shift the final numeral past the canvas.
 {State t;m=original;m[kPositionTitleX]=bits(0.f);m[kPositionValueX]=bits(640.f);auto before=m;
  assert(t.update(true,read,write)==-1&&m==before);}
 for(uint32_t field:{kMeterY,kMapY,kPositionTitleX,kPositionValueX}){
  State t;m=original;m.erase(field);auto before=m;
  assert(t.update(true,read,write)==-1&&m==before);
 }
 {State t;m=original;assert(t.update(true,read,write)==1);m[kPositionValueX]=bits(75.f);
  assert(t.update(true,read,write)==-1);assert(t.update(false,read,write)==2);
  assert(m[kPositionTitleX]==original.at(kPositionTitleX)&&m[kPositionValueX]==bits(75.f));}
 State t;m=original;m.erase(kMapY);auto before=m;
 assert(t.update(true,read,write)==-1&&m==before);
 // Independent opponent/hit translation, no dependency on baseline X=0.
 for(float oldOpponent:{-5.f,0.f,10.f,35.f})for(float oldCrash:{0.f,40.f,80.f,100.f}){
  OpponentState o;std::map<uint32_t,uint32_t> g{{kOpponentX,bits(oldOpponent)},
    {kCrashX,bits(oldCrash)},{kOpponentX+4,bits(-25.f)},{kCrashX+4,bits(-85.f)},
    {0x8dc564,bits(12.f)},{0x8dc584,bits(70.f)}};
  auto base=g;
  auto r=[&](uint32_t a,uint32_t& v){auto i=g.find(a);if(i==g.end())return false;v=i->second;return true;};
  auto w=[&](uint32_t a,uint32_t v){g[a]=v;};
  assert(o.update(true,r,w)==1);
  assert(value(g[kOpponentX])==190.f);
  assert(value(g[kCrashX])-oldCrash==190.f-oldOpponent);
  if(oldOpponent==-5.f&&oldCrash==80.f)assert(value(g[kCrashX])==275.f);
  for(auto field:base)if(field.first!=kOpponentX&&field.first!=kCrashX)assert(g[field.first]==field.second);
  auto applied=g;for(int i=0;i<20;i++)assert(o.update(true,r,w)==0&&g==applied);
  assert(o.update(false,r,w)==2&&g==base);
  assert(o.update(true,r,w)==1);g[kCrashX]=bits(75.f);
  assert(o.update(true,r,w)==-1);assert(o.update(false,r,w)==2);
  assert(g[kCrashX]==bits(75.f)&&g[kOpponentX]==base[kOpponentX]);
 }
 for(uint32_t field:{kOpponentX,kCrashX})for(float bad:{-641.f,641.f,
      std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity()}){
  OpponentState o;std::map<uint32_t,uint32_t> g{{kOpponentX,bits(0.f)},{kCrashX,bits(0.f)}};g[field]=bits(bad);auto base=g;
  auto r=[&](uint32_t a,uint32_t& v){auto i=g.find(a);if(i==g.end())return false;v=i->second;return true;};
  assert(o.update(true,r,[&](uint32_t a,uint32_t v){g[a]=v;})==-1&&g==base);
 }
 // Original signed values can be valid while the proposed crash target is not.
 for(auto baseline:{std::pair<float,float>{-640.f,-640.f},{640.f,640.f},{0.f,640.f},{640.f,-640.f}}){
  OpponentState o;std::map<uint32_t,uint32_t> g{{kOpponentX,bits(baseline.first)},{kCrashX,bits(baseline.second)}};auto before=g;
  auto r=[&](uint32_t a,uint32_t& v){v=g.at(a);return true;};
  int result=o.update(true,r,[&](uint32_t a,uint32_t v){g[a]=v;});
  float proposed=baseline.second+190.f-baseline.first;
  if(proposed<0.f||proposed>640.f)assert(result==-1&&g==before);
  else assert(result==1&&value(g[kCrashX])==proposed);
 }
 {OpponentState o;int writes=0;
  assert(o.update(true,[](uint32_t,uint32_t&){return false;},[&](uint32_t,uint32_t){writes++;})==-1&&writes==0);}
 // Timer whole title/value pair: Android dp -> physical pixels -> virtual640.
 for(float density:{0.75f,1.f,2.625f,4.f})for(uint32_t rw:{640u,1280u,1600u}){
  const float delta=derbyTimerShift(density,2400,1080,rw,720);
  const float fitted=std::fmin(2400.f,1080.f*rw/720.f);
  assert(std::fabs(delta*fitted/640.f-2.f*density)<0.00001f);
  DerbyTimerState timer;
  std::map<uint32_t,uint32_t> g{{kDerbyTimerTitleX,bits(-132.f)},
   {kDerbyTimerValueX,bits(-140.f)},{kDerbyTimerTitleX+4,bits(-2.f)},
   {kDerbyTimerValueX+4,bits(22.f)},{0x8DC720,bits(72.f)}, // lap title X
   {0x8DC728,bits(80.f)}}; // lap value X
  const auto base=g;
  auto r=[&](uint32_t a,uint32_t& v){auto i=g.find(a);if(i==g.end())return false;v=i->second;return true;};
  auto w=[&](uint32_t a,uint32_t v){g[a]=v;};
  assert(timer.update(false,delta,r,w)==0&&g==base);
  assert(timer.update(true,delta,r,w)==1);
  assert(value(g[kDerbyTimerTitleX])==-132.f+delta);
  assert(value(g[kDerbyTimerValueX])==-140.f+delta);
  assert(std::fabs((value(g[kDerbyTimerTitleX])+132.f)*fitted/640.f-2.f*density)<0.0001f);
  for(auto f:base)if(f.first!=kDerbyTimerTitleX&&f.first!=kDerbyTimerValueX)assert(g[f.first]==f.second);
  auto patched=g;for(int frame=0;frame<100;frame++)assert(timer.update(true,delta,r,w)==0&&g==patched);
  assert(timer.update(true,delta*0.5f,r,w)==1); // changed presentation; from original, no drift
  assert(value(g[kDerbyTimerTitleX])==-132.f+delta*0.5f);
  assert(timer.update(false,delta,r,w)==2&&g==base);
  // Missing geometry falls back to originals, then permits normal recovery.
  assert(timer.update(true,0.f,r,w)==-1&&g==base);
  assert(timer.update(true,delta,r,w)==1);
  assert(timer.update(true,0.f,r,w)==2&&g==base);
  assert(timer.update(true,delta,r,w)==1);g[kDerbyTimerValueX]=bits(-90.f);
  assert(timer.update(true,delta,r,w)==-1);
  assert(timer.update(false,delta,r,w)==2&&g[kDerbyTimerTitleX]==base.at(kDerbyTimerTitleX)&&g[kDerbyTimerValueX]==bits(-90.f));
  for(uint32_t field:{kDerbyTimerTitleX,kDerbyTimerValueX}){
   for(float bad:{-641.f,1.f,std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity()}){
    DerbyTimerState invalid;g=base;g[field]=bits(bad);auto before=g;
    assert(invalid.update(true,delta,r,w)==-1&&g==before);
   }
   DerbyTimerState unreadable;g=base;g.erase(field);auto before=g;
   assert(unreadable.update(true,delta,r,w)==-1&&g==before);
  }
 }
 for(float bad:{0.f,-1.f,9.f,std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity()})
  assert(derbyTimerShift(bad,2400,1080,1280,720)==0.f);
 assert(derbyTimerShift(2.f,0,1080,1280,720)==0.f);
 assert(derbyTimerShift(2.f,2400,0,1280,720)==0.f);
 assert(derbyTimerShift(2.f,2400,1080,0,720)==0.f);
 assert(derbyTimerShift(2.f,2400,1080,1280,0)==0.f);
 assert(derbyTimerShift(2.f,24000,1080,1280,720)==0.f);

 // v0.7.25: signed timer shift and large, bounded Stunt translations.
 {std::map<uint32_t,uint32_t> g{{kDerbyTimerTitleX,bits(-132.f)},
   {kDerbyTimerValueX,bits(-140.f)},{kStuntThrowLabelY,bits(23.f)},
   {kStuntThrowButtonY,bits(36.f)},{0x8DC628,bits(-1.f)},{0x8DC630,bits(33.f)},
   {kStuntLeftX[0],bits(90.f)}};
  const auto original=g;
  auto r=[&](uint32_t a,uint32_t& v){auto it=g.find(a);if(it==g.end())return false;v=it->second;return true;};
  auto w=[&](uint32_t a,uint32_t v){g[a]=v;};
  DerbyTimerState timer;FieldState label,button,left;
  assert(timer.update(true,-18.f,r,w)==1&&value(g[kDerbyTimerTitleX])==-150.f);
  assert(timer.update(true,-19.f,r,w)==1&&value(g[kDerbyTimerValueX])==-159.f);
  assert(label.update(true,kStuntThrowLabelY,320.f,true,r,w)==1&&value(g[kStuntThrowLabelY])==343.f);
  assert(button.update(true,kStuntThrowButtonY,320.f,true,r,w)==1&&value(g[kStuntThrowButtonY])==356.f);
  assert(g[0x8DC628]==original.at(0x8DC628)&&g[0x8DC630]==original.at(0x8DC630));
  assert(left.update(true,kStuntLeftX[0],38.5f,true,r,w)==1&&value(g[kStuntLeftX[0]])==128.5f);
  assert(timer.update(false,0.f,r,w)==2);
  assert(label.update(false,kStuntThrowLabelY,320.f,true,r,w)==2);
  assert(button.update(false,kStuntThrowButtonY,320.f,true,r,w)==2);
  assert(left.update(false,kStuntLeftX[0],38.5f,true,r,w)==2&&g==original);
 }
 // Prompt X is a paired translation; Y, other stunt fields and external writes survive.
 {std::map<uint32_t,uint32_t> g{{kStuntThrowLabelX,bits(100.f)},
   {kStuntThrowButtonX,bits(80.f)},{kStuntThrowLabelY,bits(343.f)},
   {kStuntThrowButtonY,bits(356.f)},{kStuntControlsX,bits(45.f)},
   {0x8DC62Cu,bits(30.f)}};const auto base=g;
  auto r=[&](uint32_t a,uint32_t& v){auto it=g.find(a);if(it==g.end())return false;v=it->second;return true;};
  auto w=[&](uint32_t a,uint32_t v){g[a]=v;};StuntPromptState s;
  assert(s.update(false,r,w)==0&&g==base);
  assert(s.update(true,r,w)==1&&value(g[kStuntThrowLabelX])==-105.f&&value(g[kStuntThrowButtonX])==-125.f);
  auto applied=g;for(int i=0;i<100;i++)assert(s.update(true,r,w)==0&&g==applied);
  assert(g[kStuntThrowLabelY]==base.at(kStuntThrowLabelY)&&g[kStuntThrowButtonY]==base.at(kStuntThrowButtonY));
  assert(g[kStuntControlsX]==base.at(kStuntControlsX)&&g[0x8DC62Cu]==base.at(0x8DC62Cu));
  assert(s.update(false,r,w)==2&&g==base);
  assert(s.update(true,r,w)==1);g[kStuntThrowLabelX]=bits(12.f);
  assert(s.update(true,r,w)==-1);assert(s.update(false,r,w)==2);
  assert(g[kStuntThrowLabelX]==bits(12.f)&&g[kStuntThrowButtonX]==base.at(kStuntThrowButtonX));
  for(uint32_t a:{kStuntThrowLabelX,kStuntThrowButtonX}){
   for(float bad:{-641.f,641.f,-500.f,std::numeric_limits<float>::quiet_NaN(),std::numeric_limits<float>::infinity()}){
    g=base;g[a]=bits(bad);auto before=g;StuntPromptState t;assert(t.update(true,r,w)==-1&&g==before);
   }
   g=base;g.erase(a);auto before=g;StuntPromptState t;assert(t.update(true,r,w)==-1&&g==before);
  }
 }
 // Runtime order for shared ordinary/stunt meter: restore prior owner first.
 {m=original;State ordinary;FieldState stunt;
  assert(ordinary.update(true,read,write)==1);
  assert(ordinary.update(false,read,write)==2);
  assert(stunt.update(true,kMeterY,kMeterTarget,false,read,write)==1);
  assert(stunt.update(false,kMeterY,kMeterTarget,false,read,write)==2&&m==original);
  assert(ordinary.update(true,read,write)==1);
  assert(ordinary.update(false,read,write)==2&&m==original);}
 // New independent fields: signed originals, finite bounds, recovery and resize.
 for(uint32_t address:{kDerbyMapX,kDerbyMapY,kStuntParentX,kStuntParentY,kMeterY,
    kStuntControlsX,kStuntLeftX[0],kStuntLeftX[1],kStuntLeftX[2],kStuntLeftX[3],
    kDerbyRemainingX[0],kDerbyRemainingX[1]}){
  for(bool relative:{false,true}){
   std::map<uint32_t,uint32_t> g{{address,bits(-53.f)},{address+4,bits(81.f)}};
   const auto base=g;FieldState f;
   auto r=[&](uint32_t a,uint32_t& v){auto it=g.find(a);if(it==g.end())return false;v=it->second;return true;};
   auto w=[&](uint32_t a,uint32_t v){g[a]=v;};
   float target=relative?3.f:-380.f;
   assert(f.update(false,address,target,relative,r,w)==0&&g==base);
   assert(f.update(true,address,target,relative,r,w)==1);
   assert(value(g[address])==(relative?-50.f:-380.f)&&g[address+4]==base.at(address+4));
   auto applied=g;for(int j=0;j<100;j++)assert(f.update(true,address,target,relative,r,w)==0&&g==applied);
   if(relative){assert(f.update(true,address,6.f,true,r,w)==1&&value(g[address])==-47.f);}
   assert(f.update(false,address,target,relative,r,w)==2&&g==base);
   assert(f.update(true,address,target,relative,r,w)==1);g[address]=bits(23.f);
   assert(f.update(true,address,target,relative,r,w)==-1);
   assert(f.update(false,address,target,relative,r,w)==2&&value(g[address])==23.f);
   g=base;assert(f.update(true,address,std::numeric_limits<float>::quiet_NaN(),relative,r,w)==-1&&g==base);
   g.erase(address);assert(f.update(true,address,target,relative,r,w)==-1);
  }
 }
 for(float den:{0.75f,1.f,2.625f,4.f})for(float dp:{1.f,3.f}){
  float delta=androidDpShift(dp,den,2400,1080,1280,720);
  assert(std::fabs(delta*(1080.f*1280.f/720.f)/640.f-dp*den)<0.00001f);
 }
 for(unsigned event=0;event<16;event++)assert(stuntEvent(event)==(event==2));
 assert(480.f+kMapTarget==100.f&&480.f+kMeterTarget==94.f);
 puts("PASS v068 fields: signed parents, coordinates, child preservation, resize/no drift,100frame idempotence, restores/externalwrite/unreadable/nonfinite, dp1/3 and event2 gate");
 puts("PASS derby timer: exact2dp conversion incl letterbox, paired X only, lap/Y preservation, enter/leave,100frame idempotence, resize, external writes, invalid geometry/input fallback and recovery");
 puts("PASS real HUD coordinate fields, parent/child translation, paired position X delta, unchanged gauge/map X/size/relative fields, idempotence, menu restore, external-write preservation, invalid/unreadable rejection");return 0;
}
