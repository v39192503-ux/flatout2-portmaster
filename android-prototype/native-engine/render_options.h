// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
inline bool fo2RenderSize(const char* text,unsigned& width,unsigned& height){
    if(!text)return false;
    const char* p=text;uint64_t w=0,h=0;
    if(*p<'0'||*p>'9')return false;
    while(*p>='0'&&*p<='9'){w=w*10+unsigned(*p++-'0');if(w>4096)return false;}
    if(*p++!='x'||*p<'0'||*p>'9')return false;
    while(*p>='0'&&*p<='9'){h=h*10+unsigned(*p++-'0');if(h>2160)return false;}
    if(*p||w<320||h<240||w<h||w*h>8388608)return false;
    width=unsigned(w);height=unsigned(h);return true;
}
