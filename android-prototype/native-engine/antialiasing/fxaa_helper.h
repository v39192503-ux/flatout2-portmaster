// FlatOut Android final-backbuffer FXAA adaptation, 2026-11-16.
// Source pin, modifications and dual notices: antialiasing/README.md and upstream/.
/**
Basic FXAA implementation based on the code on geeks3d.com with the
modification that the texture2DLod stuff was removed since it's
unsupported by WebGL.

--

From:
https://github.com/mitsuhiko/webgl-meincraft

Copyright (c) 2011 by Armin Ronacher.

Some rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:

    * Redistributions of source code must retain the above copyright
      notice, this list of conditions and the following disclaimer.

    * Redistributions in binary form must reproduce the above
      copyright notice, this list of conditions and the following
      disclaimer in the documentation and/or other materials provided
      with the distribution.

    * The names of the contributors may not be used to endorse or
      promote products derived from this software without specific
      prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
*/


static const char* fo2FxaaVS = R"FO2(attribute vec2 a_pos; attribute vec2 a_uv; varying highp vec2 v_uv;
void main(){ gl_Position = vec4(a_pos, 0.0, 1.0); v_uv = a_uv; }
)FO2";
static const char* fo2FxaaFS = R"FO2(precision highp float;
uniform sampler2D u_tex; uniform highp vec2 u_aaStep;
varying highp vec2 v_uv;
void main() {
    vec4 color;
    highp vec2 inverseVP = u_aaStep;
    vec3 rgbNW = texture2D(u_tex, (v_uv + vec2(-1.0, -1.0) * inverseVP)).xyz;
    vec3 rgbNE = texture2D(u_tex, (v_uv + vec2(1.0, -1.0) * inverseVP)).xyz;
    vec3 rgbSW = texture2D(u_tex, (v_uv + vec2(-1.0, 1.0) * inverseVP)).xyz;
    vec3 rgbSE = texture2D(u_tex, (v_uv + vec2(1.0, 1.0) * inverseVP)).xyz;
    vec4 texColor = texture2D(u_tex, v_uv);
    vec3 rgbM  = texColor.xyz;
    vec3 luma = vec3(0.299, 0.587, 0.114);
    float lumaNW = dot(rgbNW, luma);
    float lumaNE = dot(rgbNE, luma);
    float lumaSW = dot(rgbSW, luma);
    float lumaSE = dot(rgbSE, luma);
    float lumaM  = dot(rgbM,  luma);
    float lumaMin = min(lumaM, min(min(lumaNW, lumaNE), min(lumaSW, lumaSE)));
    float lumaMax = max(lumaM, max(max(lumaNW, lumaNE), max(lumaSW, lumaSE)));
    
    if (lumaMax - lumaMin < max(0.0312, lumaMax * 0.125)) { gl_FragColor = texColor; return; }
    highp vec2 dir;
    dir.x = -((lumaNW + lumaNE) - (lumaSW + lumaSE));
    dir.y =  ((lumaNW + lumaSW) - (lumaNE + lumaSE));
    
    float dirReduce = max((lumaNW + lumaNE + lumaSW + lumaSE) *
                          (0.25 * (1.0 / 8.0)), (1.0 / 128.0));
    
    float rcpDirMin = 1.0 / (min(abs(dir.x), abs(dir.y)) + dirReduce);
    dir = min(vec2(8.0, 8.0),
              max(vec2(-8.0, -8.0),
              dir * rcpDirMin)) * inverseVP;
    
    vec3 rgbA = 0.5 * (
        texture2D(u_tex, v_uv + dir * (1.0 / 3.0 - 0.5)).xyz +
        texture2D(u_tex, v_uv + dir * (2.0 / 3.0 - 0.5)).xyz);
    vec3 rgbB = rgbA * 0.5 + 0.25 * (
        texture2D(u_tex, v_uv + dir * -0.5).xyz +
        texture2D(u_tex, v_uv + dir * 0.5).xyz);

    float lumaB = dot(rgbB, luma);
    if ((lumaB < lumaMin) || (lumaB > lumaMax))
        color = vec4(rgbA, texColor.a);
    else
        color = vec4(rgbB, texColor.a);
    gl_FragColor = vec4(color.rgb, 1.0);
}

)FO2";
// Called only with the owning GL context current. Every failed temporary object is deleted.
static GLuint fo2CreateFxaaProgram(bool invalidShaderForProbe = false) {
    GLuint shaders[2] = {0, 0};
    GLuint program = 0;
    const char* sources[2] = {fo2FxaaVS, invalidShaderForProbe ? "intentional invalid shader" : fo2FxaaFS};
    for (int i = 0; i < 2; ++i) {
        shaders[i] = glCreateShader(i == 0 ? GL_VERTEX_SHADER : GL_FRAGMENT_SHADER);
        if (!shaders[i]) break;
        glShaderSource(shaders[i], 1, &sources[i], nullptr);
        glCompileShader(shaders[i]);
        GLint ok = 0; glGetShaderiv(shaders[i], GL_COMPILE_STATUS, &ok);
        if (!ok) {
            char log[2048] = {}; glGetShaderInfoLog(shaders[i], sizeof log, nullptr, log);
            std::fprintf(stderr, "[FO2 AA] FXAA shader compile failed: %s\n", log);
            break;
        }
        if (i == 1) {
            program = glCreateProgram();
            if (program) {
                glAttachShader(program, shaders[0]); glAttachShader(program, shaders[1]);
                glBindAttribLocation(program, 0, "a_pos"); glBindAttribLocation(program, 1, "a_uv");
                glLinkProgram(program); glGetProgramiv(program, GL_LINK_STATUS, &ok);
                if (!ok) {
                    char log[2048] = {}; glGetProgramInfoLog(program, sizeof log, nullptr, log);
                    std::fprintf(stderr, "[FO2 AA] FXAA program link failed: %s\n", log);
                    glDeleteProgram(program); program = 0;
                }
            }
        }
    }
    for (GLuint shader : shaders) if (shader) glDeleteShader(shader);
    std::fprintf(stderr, program ? "[FO2 AA] FXAA active (postprocess, not MSAA)\n" : "[FO2 AA] FXAA unavailable; falling back to Off scaler\n");
    return program;
}
static bool fo2FxaaRequested() {
    const char* mode = std::getenv("FO2_AA");
    return mode && std::strcmp(mode, "fxaa") == 0;
}
