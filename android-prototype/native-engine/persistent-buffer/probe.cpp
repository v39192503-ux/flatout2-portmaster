#include <GLES3/gl31.h>
#include <EGL/egl.h>
#include <algorithm>
#include <atomic>
#include <ctime>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <vector>
#include <cassert>

// Test resolver uses the same driver entrypoints as SDL's GLES resolver. This is
// a native EGL component test, not a test of SDL Activity/context initialization.
static bool failMap = false;
static void* mapProbe(GLenum t, GLintptr o, GLsizeiptr n, GLbitfield flags) {
    if (failMap) return nullptr;
    return glMapBufferRange(t, o, n, flags);
}
extern "C" void* SDL_GL_GetProcAddress(const char* name) {
    if (!std::strcmp(name, "glMapBufferRange")) return reinterpret_cast<void*>(&mapProbe);
    return reinterpret_cast<void*>(eglGetProcAddress(name));
}
using UINT = unsigned;
using DWORD = unsigned;
static constexpr DWORD D3DLOCK_READONLY=0x10, D3DLOCK_NOOVERWRITE=0x1000, D3DLOCK_DISCARD=0x2000;
static uint32_t present = 1;
extern "C" uint32_t getD3D9PresentCount() { return present; }
struct GlesBufferUse {
    uint32_t orphanFrame=~0u, drawFrame=~0u; UINT drawLo=0, drawHi=0;
    void noteDraw(UINT lo, UINT hi) {
        if (drawFrame != present || drawLo >= drawHi) { drawFrame=present;drawLo=lo;drawHi=hi;return; }
        drawLo=std::min(drawLo,lo);drawHi=std::max(drawHi,hi);
    }
};
#include "persistent_buffer.h"
static GLuint shader(GLenum type,const char* src) {
    GLuint s=glCreateShader(type);glShaderSource(s,1,&src,nullptr);glCompileShader(s);
    GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);assert(ok);return s;
}
static void triangle(std::vector<uint8_t>& cpu, size_t off, float r,float g,float b) {
    const float v[18]={-1,-1,r,g,b,1,3,-1,r,g,b,1,-1,3,r,g,b,1};
    std::memcpy(cpu.data()+off,v,sizeof(v));
}
static void pixel(int x, const uint8_t* wanted) {
    uint8_t p[4]={};glReadPixels(x,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);
    assert(!std::memcmp(p,wanted,4));
}
extern "C" int run_probe(int disabled) {
    if (disabled) setenv("FO2_PERSISTENT_BUFFERS","0",1);
    std::vector<uint8_t> cpu(1u<<20,0x5a);
    GLuint vbo=0;glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);
    GlesPersistentBuffer pb;
    const bool initialized=pb.initialize(GL_ARRAY_BUFFER,vbo,cpu.size(),cpu.data());
    if (disabled) { assert(!initialized&&!pb.mapped);glBufferData(GL_ARRAY_BUFFER,cpu.size(),cpu.data(),GL_DYNAMIC_DRAW);assert(glGetError()==0);glDeleteBuffers(1,&vbo);return 2; }
    assert(initialized && pb.mapped && !std::memcmp(pb.mapped,cpu.data(),cpu.size()));
    const GLuint original=vbo;
    GlesBufferUse use;
    const uint64_t beginWaits=glesPersistentWaitCount();
    triangle(cpu,0,1,0,0);
    assert(pb.upload(cpu.size(),0,72,cpu.data(),D3DLOCK_NOOVERWRITE,use));
    assert(glesPersistentWaitCount()==beginWaits+1);
    triangle(cpu,128,0,0,1);
    assert(pb.upload(cpu.size(),128,72,cpu.data(),D3DLOCK_NOOVERWRITE,use));
    assert(glesPersistentWaitCount()==beginWaits+1);
    assert(pb.mapped[512]==0x5a);
    cpu[512]=0x77;
    pb.upload(cpu.size(),512,1,cpu.data(),D3DLOCK_READONLY,use);
    assert(pb.mapped[512]==0x5a&&glesPersistentWaitCount()==beginWaits+1);
    const char* vs="#version 300 es\nin vec2 p;in vec4 c;out vec4 color;void main(){gl_Position=vec4(p,0,1);color=c;}";
    const char* fs="#version 300 es\nprecision mediump float;in vec4 color;out vec4 pixel;void main(){pixel=color;}";
    GLuint sv=shader(GL_VERTEX_SHADER,vs),sf=shader(GL_FRAGMENT_SHADER,fs),pr=glCreateProgram();
    glAttachShader(pr,sv);glAttachShader(pr,sf);glBindAttribLocation(pr,0,"p");glBindAttribLocation(pr,1,"c");glLinkProgram(pr);
    GLint ok=0;glGetProgramiv(pr,GL_LINK_STATUS,&ok);assert(ok);glUseProgram(pr);
    glEnableVertexAttribArray(0);glEnableVertexAttribArray(1);
    glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,24,nullptr);glVertexAttribPointer(1,4,GL_FLOAT,GL_FALSE,24,reinterpret_cast<void*>(8));
    glViewport(0,0,16,16);glDrawArrays(GL_TRIANGLES,0,3);use.noteDraw(0,72);
    triangle(cpu,0,0,1,0);
    pb.upload(cpu.size(),0,72,cpu.data(),D3DLOCK_NOOVERWRITE,use);
    assert(glesPersistentWaitCount()==beginWaits+2);
    glViewport(16,0,16,16);glDrawArrays(GL_TRIANGLES,0,3);use.noteDraw(0,72);
    const uint8_t red[4]={255,0,0,255},green[4]={0,255,0,255},blue[4]={0,0,255,255};
    pixel(8,red);pixel(24,green);
    // Reuse across frames must wait even with a disjoint previous frame range.
    ++present;triangle(cpu,0,0,0,1);pb.upload(cpu.size(),0,72,cpu.data(),D3DLOCK_NOOVERWRITE,use);
    assert(glesPersistentWaitCount()==beginWaits+3);
    glViewport(0,0,16,16);glDrawArrays(GL_TRIANGLES,0,3);use.noteDraw(0,72);pixel(8,blue);
    cpu[9000]=0x63;pb.upload(cpu.size(),0,72,cpu.data(),D3DLOCK_DISCARD,use);
    assert(pb.mapped[9000]==0x63&&pb.mapped[512]==0x77&&glesPersistentWaitCount()==beginWaits+4);
    cpu[8000]=0x42;pb.upload(cpu.size(),8000,1,cpu.data(),0,use);
    assert(pb.mapped[8000]==0x42&&glesPersistentWaitCount()==beginWaits+5&&vbo==original);
    // Index target follows the exact same allocation/upload helper.
    GLuint ibo=0;glGenBuffers(1,&ibo);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,ibo);
    GlesPersistentBuffer ip;GlesBufferUse iu;std::vector<uint8_t> idx(4096,0x44);
    const uint16_t indices[3]={0,1,2};std::memcpy(idx.data(),indices,sizeof(indices));
    assert(ip.initialize(GL_ELEMENT_ARRAY_BUFFER,ibo,idx.size(),idx.data()));
    ip.upload(idx.size(),0,6,idx.data(),D3DLOCK_NOOVERWRITE,iu);
    glViewport(16,0,16,16);glDrawElements(GL_TRIANGLES,3,GL_UNSIGNED_SHORT,nullptr);iu.noteDraw(0,6);pixel(24,blue);
    assert(ip.mapped[128]==0x44);
    // Force map failure after immutable allocation: old name must be recreated
    // and normal BufferData must remain legal on the replacement.
    GLuint broken=0;glGenBuffers(1,&broken);glBindBuffer(GL_ARRAY_BUFFER,broken);
    GlesPersistentBuffer fallback;failMap=true;
    assert(!fallback.initialize(GL_ARRAY_BUFFER,broken,cpu.size(),cpu.data()));failMap=false;
    glBufferData(GL_ARRAY_BUFFER,cpu.size(),cpu.data(),GL_DYNAMIC_DRAW);
    assert(glGetError()==GL_NO_ERROR&&!fallback.mapped&&glesPersistentStats().fallbacks==1);
    glFinish();glDeleteBuffers(1,&broken);glDeleteBuffers(1,&ibo);glDeleteBuffers(1,&vbo);
    glDeleteProgram(pr);glDeleteShader(sv);glDeleteShader(sf);
    assert(glGetError()==GL_NO_ERROR);
    std::printf("persistent helper probe passed: waits=%llu writes=%llu overlap pixels red/green, frame reuse blue, index blue, fallbacks=%llu\n",
                static_cast<unsigned long long>(glesPersistentWaitCount()),static_cast<unsigned long long>(glesPersistentWriteCount()),static_cast<unsigned long long>(glesPersistentStats().fallbacks));
    return 1;
}
