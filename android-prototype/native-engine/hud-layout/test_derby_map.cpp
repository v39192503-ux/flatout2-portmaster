// SPDX-License-Identifier: MIT
#include "hud_layout.h"
#include <cassert>
#include <map>
#include <cmath>
int main(){
 using namespace fo2hud;
 std::map<uint32_t,uint32_t> m={{kDerbyMapX,bits(-40)},{kDerbyMapY,bits(-290)},{kDerbyMapSizeX,bits(256)},{kDerbyMapSizeY,bits(256)},{kDerbyMapIconSize,bits(15)}};
 auto r=[&](uint32_t a,uint32_t& b){auto i=m.find(a);if(i==m.end())return false;b=i->second;return true;};
 auto w=[&](uint32_t a,uint32_t b){m[a]=b;}; DerbyMapState s;
 auto run=[&](bool on,float density){return s.update(on,density,1600,720,1600,720,r,w);};
 assert(run(true,3)==1);
 assert(std::fabs(value(m[kDerbyMapSizeX])-243.2f)<.001f);
 assert(std::fabs(value(m[kDerbyMapIconSize])-14.25f)<.001f);
 assert(std::fabs((value(m[kDerbyMapX])+value(m[kDerbyMapSizeX])/2)-(6+128-4.5f*640/1600))<.001f);
 assert(std::fabs((value(m[kDerbyMapY])+value(m[kDerbyMapSizeY])/2)-(-380+128-4.5f*480/720))<.001f);
 assert(run(true,3)==0); assert(run(true,4)==1); assert(run(true,4)==0);
 assert(run(false,4)==2); assert(value(m[kDerbyMapX])==-40); assert(value(m[kDerbyMapIconSize])==15);
 assert(run(true,3)==1); assert(run(true,0)==2); assert(value(m[kDerbyMapSizeX])==256);
 m[kDerbyMapSizeY]=bits(NAN);assert(run(true,3)==-1);assert(value(m[kDerbyMapX])==-40);
 m[kDerbyMapSizeY]=bits(256);assert(run(true,3)==1);m[kDerbyMapIconSize]=bits(99);assert(run(true,3)==-1);assert(run(false,3)==2);assert(value(m[kDerbyMapIconSize])==99);
}
