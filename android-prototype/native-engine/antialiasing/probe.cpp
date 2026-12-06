#include <GLES3/gl3.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <chrono>
#include <atomic>
#include <cstdint>
static GLuint testTexture=0;
static unsigned g_nfsScreenRotation=0;
static std::atomic<bool> g_screenshotRequest{false};
namespace d3d9_gles {
static bool compileGLShader(GLenum type,const char* source,GLuint& shader,const char*) {
 shader=glCreateShader(type);glShaderSource(shader,1,&source,nullptr);glCompileShader(shader);GLint ok=0;glGetShaderiv(shader,GL_COMPILE_STATUS,&ok);return ok;
}
}
#include "probe_scaler.inc"
static void draw(GLuint& p,int w,int h) {
    GLint texLoc=p ? glGetUniformLocation(p,"u_tex") : -1;
    scaleBlit(testTexture,float(w),float(h),w,h,p,texLoc,1);
}
extern "C" int run_probe(const char* output) {
    const int w=256,h=128;
    setenv("FO2_AA","off",1);if(fo2FxaaRequested())return 10;
    setenv("FO2_AA","fxaa",1);if(!fo2FxaaRequested())return 11;
    GLuint aa=0,off=0;
    GLuint bad=fo2CreateFxaaProgram(true);if(bad)return 13;
    if(glGetError()!=GL_NO_ERROR)return 14;
    std::vector<unsigned char> src(w*h*4),a(src.size()),b(src.size()),fallback(src.size());
    for(int y=0;y<h;y++)for(int x=0;x<w;x++) {
        int c=(x+0.5 > 0.6*(y+0.5)+60)?255:0;
        for(int k=0;k<3;k++)src[(y*w+x)*4+k]=c;src[(y*w+x)*4+3]=255;
    }
    GLuint t;glGenTextures(1,&t);testTexture=t;glBindTexture(GL_TEXTURE_2D,t);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,src.data());glViewport(0,0,w,h);
    setenv("FO2_AA","off",1);
    draw(off,w,h);glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,a.data());
    setenv("FO2_AA","fxaa",1);
    draw(aa,w,h);if(!aa)return 12;glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,b.data());
    GLint restoredMin=0,restoredMag=0;glGetTexParameteriv(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,&restoredMin);glGetTexParameteriv(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,&restoredMag);if(restoredMin!=GL_NEAREST||restoredMag!=GL_NEAREST)return 19;
    draw(off,w,h);glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,fallback.data());
    if(a!=src||fallback!=a)return 15;
    int changed=0,gray=0,flatChanged=0; double mseOff=0,mseAA=0;
    for(int y=2;y<h-2;y++)for(int x=2;x<w-2;x++) {
        int i=(y*w+x)*4;
        changed+=a[i]!=b[i];gray+=b[i]>0&&b[i]<255;
        if(std::fabs((x+0.5)-(0.6*(y+0.5)+60))>4 && a[i]!=b[i])flatChanged++;
        int covered=0;
        for(int yy=0;yy<16;yy++)for(int xx=0;xx<16;xx++)covered+=x+(xx+0.5)/16. >0.6*(y+(yy+0.5)/16.)+60;
        double ideal=255.*covered/256.;mseOff+=(a[i]-ideal)*(a[i]-ideal);mseAA+=(b[i]-ideal)*(b[i]-ideal);
    }
    if(!changed||!gray||flatChanged||mseAA>=mseOff)return 16;
    for(int mode=0;mode<2;mode++) {
        char name[1024];std::snprintf(name,sizeof name,"%s/%s.ppm",output,mode?"fxaa":"off");FILE* f=std::fopen(name,"wb");if(!f)return 17;
        std::fprintf(f,"P6\n%d %d\n255\n",w,h);auto& px=mode?b:a;
        for(int y=h-1;y>=0;y--)for(int x=0;x<w;x++)std::fwrite(&px[(y*w+x)*4],1,3,f);std::fclose(f);
    }
    double times[2];
    for(int mode=0;mode<2;mode++) {glFinish();auto start=std::chrono::steady_clock::now();for(int n=0;n<100;n++)draw(mode?aa:off,w,h);glFinish();times[mode]=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/100;}
    GLenum error=glGetError();
    std::printf("{\"changed_pixels\":%d,\"intermediate_pixels\":%d,\"flat_changed\":%d,\"mse_off_sum\":%.3f,\"mse_fxaa_sum\":%.3f,\"off_ms\":%.6f,\"fxaa_ms\":%.6f,\"gl_error\":%u,\"texture_filter_restored\":true,\"off_identity\":true,\"invalid_shader_fallback_identity\":true}\n",changed,gray,flatChanged,mseOff,mseAA,times[0],times[1],error);
    glDeleteTextures(1,&t);glDeleteProgram(aa);glDeleteProgram(off);return error?18:0;
}
