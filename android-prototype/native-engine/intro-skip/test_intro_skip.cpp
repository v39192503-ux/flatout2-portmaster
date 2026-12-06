// SPDX-License-Identifier: MIT
#include "intro_skip.h"
extern "C" int run_tests() {
    const char* yes[]={"data/video/nvidia.avi","data/video/empire.avi","data/video/bugbear.avi","data/video/intrognl.avi","data/video/introinl.avi"};
    const char* no[]={nullptr,"","data/video/bg_main.avi","data/video/bg_race.avi","data/video/trackintro.avi","data/video/intro.avi","data/video/introeng.avi","data/video/intrognl.avi.bak","data/video/nvidia.av","data/video/nvidia.avi.extra","data/video/NVIDIA.avi","other/data/video/bugbear.avi"};
    int count=0;
    for (const char* name:yes) {if(!fo2IsBootMovie(name))return -1; ++count;}
    for (const char* name:no) {if(fo2IsBootMovie(name))return -2; ++count;}
    return count;
}
