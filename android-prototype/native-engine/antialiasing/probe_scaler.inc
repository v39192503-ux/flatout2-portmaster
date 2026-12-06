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

static void scaleBlit(GLuint tex, float bw, float bh, int screenW, int screenH, GLuint& prog, GLint& texLoc, uint32_t frame) { 
    if (!prog && fo2FxaaRequested()) {
        prog = fo2CreateFxaaProgram();
        if (prog) texLoc = glGetUniformLocation(prog, "u_tex");
    }
    if (!prog) {
        const char* vs =
            "attribute vec2 a_pos; attribute vec2 a_uv; varying highp vec2 v_uv;\n"
            "void main(){ gl_Position = vec4(a_pos, 0.0, 1.0); v_uv = a_uv; }\n";
        const char* fs =
            "precision mediump float; uniform sampler2D u_tex; uniform highp vec2 u_step; uniform float u_sharp, u_boost;\n"
            "varying highp vec2 v_uv;\n"
            "void main(){\n"
            "  vec3 c = texture2D(u_tex, v_uv).rgb;\n"
            "  vec3 t0 = texture2D(u_tex, v_uv + vec2(-u_step.x, -u_step.y)).rgb, t1 = texture2D(u_tex, v_uv + vec2(u_step.x, -u_step.y)).rgb;\n"
            "  vec3 t2 = texture2D(u_tex, v_uv + vec2(-u_step.x, u_step.y)).rgb, t3 = texture2D(u_tex, v_uv + vec2(u_step.x, u_step.y)).rgb;\n"
            "  vec3 a = 0.25 * (t0 + t1 + t2 + t3);\n"
            "  vec3 m = max(max(t0, t1), max(t2, t3));\n"
            "  vec3 s = clamp(a + u_sharp * (c - a), 0.0, 1.0);\n"
            // a thin stroke much brighter than its surroundings (text): keep it at the brightest tap
            "  float d = dot(m - a, vec3(0.299, 0.587, 0.114));\n"
            "  gl_FragColor = vec4(mix(s, max(s, m), u_boost * smoothstep(0.06, 0.25, d)), 1.0);\n"
            "}\n";
        GLuint v = 0, f = 0;
        d3d9_gles::compileGLShader(GL_VERTEX_SHADER, vs, v, "scaler VS");
        d3d9_gles::compileGLShader(GL_FRAGMENT_SHADER, fs, f, "scaler PS");
        prog = glCreateProgram();
        glAttachShader(prog, v);
        glAttachShader(prog, f);
        glBindAttribLocation(prog, 0, "a_pos");
        glBindAttribLocation(prog, 1, "a_uv");
        glLinkProgram(prog);
        texLoc = glGetUniformLocation(prog, "u_tex");
    }
    // (two callers, two programs: the presenter thread's and the direct path's)
    const GLint stepLoc = glGetUniformLocation(prog, "u_step"), sharpLoc = glGetUniformLocation(prog, "u_sharp"),
                boostLoc = glGetUniformLocation(prog, "u_boost");
    // Fit the image into the screen as the player sees it (a rotated panel swaps width and height),
    // keeping its aspect: black bars on the sides or top and bottom.
    const bool rot = g_nfsScreenRotation == 90 || g_nfsScreenRotation == 270;
    const float lw = static_cast<float>(rot ? screenH : screenW), lh = static_cast<float>(rot ? screenW : screenH);
    float ex = 1.0f, ey = 1.0f;
    if (bw / bh > lw / lh) ey = (lw / lh) / (bw / bh); else ex = (bw / bh) / (lw / lh);
    struct V { float x, y, u, v; };
    V q[4] = {{-ex, -ey, 0, 0}, {ex, -ey, 1, 0}, {-ex, ey, 0, 1}, {ex, ey, 1, 1}};
    for (V& p : q) {
        const float x = p.x, y = p.y;
        if (g_nfsScreenRotation == 90) { p.x = y; p.y = -x; }
        else if (g_nfsScreenRotation == 270) { p.x = -y; p.y = x; }
    }
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    glViewport(0, 0, screenW, screenH);
    glDisable(GL_SCISSOR_TEST);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_STENCIL_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_BLEND);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
    if (ex < 1.0f || ey < 1.0f) {
        glClearColor(0, 0, 0, 1);
        glClear(GL_COLOR_BUFFER_BIT);
    }
    glUseProgram(prog);
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D, tex);
    glUniform1i(texLoc, 0);
    const GLint aaStepLoc = glGetUniformLocation(prog, "u_aaStep");
    GLint aaMin = GL_LINEAR, aaMag = GL_LINEAR;
    if (aaStepLoc >= 0) {
        glUniform2f(aaStepLoc, 1.0f / bw, 1.0f / bh);
        // The kept COPY backbuffer may be NEAREST. FXAA's subpixel taps need linear filtering.
        glGetTexParameteriv(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, &aaMin);
        glGetTexParameteriv(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, &aaMag);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    }
    {
        // a quarter of a screen pixel, in texture coordinates; sharpening only when the image shrinks
        static const float sharpen = [] { const char* e = std::getenv("AS2_SHARPEN"); return e ? std::strtof(e, nullptr) : 0.6f; }();
        const float shownW = 2.0f * ex * 0.5f * lw, shownH = 2.0f * ey * 0.5f * lh;   // on-screen size of the image
        const float sx = bw / shownW, sy = bh / shownH;                              // source pixels per screen pixel
        const bool shrinks = sx > 1.01f || sy > 1.01f;
        glUniform2f(stepLoc, shrinks ? 0.25f * sx / bw : 0.0f, shrinks ? 0.25f * sy / bh : 0.0f);
        glUniform1f(sharpLoc, shrinks ? 1.0f + sharpen : 1.0f);
        // AS2_TEXT_BOOST (0..1, default 0.8): how far thin bright strokes keep their brightest tap
        static const float boost = [] { const char* e = std::getenv("AS2_TEXT_BOOST"); return e ? std::strtof(e, nullptr) : 0.8f; }();
        glUniform1f(boostLoc, shrinks ? boost : 0.0f);
    }
    glBindBuffer(GL_ARRAY_BUFFER, 0);
    glEnableVertexAttribArray(0);
    glEnableVertexAttribArray(1);
    for (GLuint i = 2; i < 16; ++i) glDisableVertexAttribArray(i);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, sizeof(V), &q[0].x);
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, sizeof(V), &q[0].u);
    glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
    if (aaStepLoc >= 0) {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, aaMin);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, aaMag);
    }
    // L1 + R2: what the panel shows, as screenshot_N.ppm next to the game.
    if (g_screenshotRequest.exchange(false)) {
        std::vector<uint8_t> shot(static_cast<size_t>(screenW) * screenH * 4);
        glReadPixels(0, 0, screenW, screenH, GL_RGBA, GL_UNSIGNED_BYTE, shot.data());
        char name[48];
        for (int n = 1; n < 10000; ++n) {
            std::snprintf(name, sizeof name, "screenshot_%d.ppm", n);
            if (FILE* existing = std::fopen(name, "rb")) { std::fclose(existing); continue; }
            if (FILE* fp = std::fopen(name, "wb")) {
                std::fprintf(fp, "P6\n%d %d\n255\n", screenW, screenH);
                for (int y = screenH - 1; y >= 0; --y)
                    for (int x = 0; x < screenW; ++x) std::fwrite(&shot[(static_cast<size_t>(y) * screenW + x) * 4], 1, 3, fp);
                std::fclose(fp);
                std::printf("[NFSU2] Screenshot saved: %s\n", name);
            }
            break;
        }
    }
    // Smoke tests: what the panel shows (after scaling), next to the back-buffer captures.
    static const bool diag = std::getenv("NFSU2_DIAG_FRAMES") != nullptr;
    if (diag && (frame == 1250 || frame == 1800 || frame == 2300)) {
        std::vector<uint8_t> px(static_cast<size_t>(screenW) * screenH * 4);
        glReadPixels(0, 0, screenW, screenH, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
        char path[64];
        std::snprintf(path, sizeof path, "diag_screen_%u.ppm", frame);
        if (FILE* fp = std::fopen(path, "wb")) {
            std::fprintf(fp, "P6\n%d %d\n255\n", screenW, screenH);
            for (int y = screenH - 1; y >= 0; --y)
                for (int x = 0; x < screenW; ++x) std::fwrite(&px[(static_cast<size_t>(y) * screenW + x) * 4], 1, 3, fp);
            std::fclose(fp);
        }
    }
}
