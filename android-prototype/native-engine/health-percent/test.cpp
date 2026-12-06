// ARM64 component fixture. Font calls are intercepted; this is not game rendering.
#include <cstdint>
#include <cstring>
#include <cmath>
#include <cassert>
#include <string>
#include <vector>
static std::vector<uint8_t> mem(0x900000);
#define ADDR(a) (mem.data()+(uint32_t)(a))
#define MEM32(a) (*(uint32_t*)ADDR(a))
#define MEM16(a) (*(uint16_t*)ADDR(a))
#define MEM8(a) (*(uint8_t*)ADDR(a))
static uint32_t eax,ecx,edx,ebx,ebp,esi,edi,esp;
#define PUSH32(s,v) do {uint32_t hp_push_v=(v); (s)-=4;MEM32(s)=hp_push_v;}while(0)
#define RECOMP_CALL(f) do {PUSH32(esp,0xDEADDEADu);f();}while(0)
#define RECOMP_FLAGS_IN() ((void)0)
static unsigned draws=0;
static bool missing=false;
static std::string label;
static float outx,outy,outscale;
static const uint32_t font=0x20000;
static void sub_00451840(){assert(MEM32(esp)==0xDEADDEADu);assert(MEM32(esp+4)==0x40000);assert(MEM32(esp+8)==0x66BDAC);eax=missing?0:font;esp+=12;}
// Mirror audited save/set and restore contracts; the production game bodies run separately.
static void sub_00462D30(){assert(ecx==font);assert(esi==1);assert(MEM32(esp+12)==0xFFFFFFFFu);for(unsigned i=0;i<0x38;i++) MEM8(edx+i)=MEM8(font+i); MEM32(edx+0x38)=MEM32(font+0x4C);MEM32(edx+0x3C)=MEM32(font+0x50);MEM32(font+4)=MEM32(esp+12);MEM32(font+0x4C)=MEM32(esp+4);MEM32(font+0x50)=MEM32(esp+8); MEM32(font+0x34)=1;esp+=16;}
static void sub_0054E880(){assert(MEM32(esp+4)==font);assert(MEM32(font+4)==0xFFFFFFFFu);assert(MEM32(font+0x34)==1);label.clear();for(unsigned i=0;i<5;i++){auto c=MEM16(eax+2*i);if(!c)break;label+=(char)c;}outx=*(float*)ADDR(esp+8);outy=*(float*)ADDR(esp+12);outscale=*(float*)ADDR(font+0x50);draws++;esp+=16;}
static void sub_00462CD0(){for(unsigned i=0;i<0x38;i++) MEM8(font+i)=MEM8(ecx+i); MEM32(font+0x4C)=MEM32(ecx+0x38);MEM32(font+0x50)=MEM32(ecx+0x3C);esp+=4;}
static void invoke(){uint32_t _cf=9,_flag_a=8,_flag_b=7,_flag_k=6;int _fpu_cmp=5;
#include "draw.inc"
assert(_cf==9&&_flag_a==8&&_flag_b==7&&_flag_k==6&&_fpu_cmp==5);
}
static void run(float fraction,float scale,const char* expected,unsigned role=0){
 eax=1;ecx=2;edx=3;ebx=0x10000;ebp=5;esi=6;edi=7;esp=0x80000;
 MEM32(ebx+0x148)=0x30000;MEM32(0x30004)=0x30100;MEM8(0x3001C)=2;
 *(float*)ADDR(0x30110)=180;*(float*)ADDR(0x30114)=20;
 *(float*)ADDR(ebx+0xE00)=2*scale;*(float*)ADDR(ebx+0xE04)=2*scale;
 *(float*)ADDR(esp+0xB0)=1;*(float*)ADDR(esp+0xB4)=1;
 *(float*)ADDR(esp+0xA4)=300;*(float*)ADDR(esp+0xA8)=160;*(float*)ADDR(esp+0x14)=fraction;
 MEM32(esp+0xAC)=role;MEM32(0x8E8434)=0x40000;*(float*)ADDR(0x6993F8)=0.5f;*(float*)ADDR(font+0x10)=-1;*(float*)ADDR(font+0xC)=24;MEM32(font+0x34)=2;MEM32(font+4)=0x12345678;
 uint8_t savedfont[0x60];std::memcpy(savedfont,ADDR(font),sizeof(savedfont));unsigned before=draws;
 invoke();assert(eax==1&&ecx==2&&edx==3&&ebx==0x10000&&ebp==5&&esi==6&&edi==7&&esp==0x80000);
 assert(std::memcmp(savedfont,ADDR(font),sizeof(savedfont))==0);
 if(expected){assert(draws==before+1);assert(label==expected);assert(std::fabs(outx-780*scale)<0.001);assert(std::fabs(outy-(340.f-11.f*.5f*(49.28f*(role==0?1.05f:role==1?1.10f:1.f)/24))*scale)<0.001);assert(std::fabs(outscale-(49.28f*scale*(role==0?1.05f:role==1?1.10f:1.f)/24))<0.001);}else assert(draws==before);
}
extern "C" int run_health_tests(){run(1,1,"100%");run(.73f,1,"73%");run(.01f,1,"1%");run(0,1,"0%");run(-5,1,"0%");run(5,1,"100%");run(.73f,.75f,"73%");run(1,.75f,"100%",1);run(.5f,.75f,"50%",1);run(0,.75f,"0%",1);run(.5f,1,"50%",2);run(NAN,1,nullptr);missing=true;run(.5f,1,nullptr);return 0;}
