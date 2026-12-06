"""Generate exact stage replacements and shared test/integration shader helper."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
R=H.parents[2]
PORT=R/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
rel='runtime/d3d9_gles/d3d9_gles.cpp'
s=(PORT/rel).read_text()
u=(H/'upstream/fxaa.glsl').read_text()
notice=u[:u.index('#ifndef')]
body=u[u.index('    vec4 color;'):u.index('#pragma glslify')]
body=body.replace('vec2(1.0 / resolution.x, 1.0 / resolution.y)','u_aaStep').replace('mediump vec2','highp vec2')
for coord,offset in [('v_rgbNW','vec2(-1.0, -1.0)'),('v_rgbNE','vec2(1.0, -1.0)'),('v_rgbSW','vec2(-1.0, 1.0)'),('v_rgbSE','vec2(1.0, 1.0)')]:
 body=body.replace(coord,'(v_uv + '+offset+' * inverseVP)')
body=body.replace('v_rgbM','v_uv').replace('fragCoord * inverseVP','v_uv').replace('tex,','u_tex,')
body=body.replace('    mediump vec2 dir;', '    if (lumaMax - lumaMin < max(0.0312, lumaMax * 0.125)) { gl_FragColor = texColor; return; }\n    highp vec2 dir;')
# already changed mediump to highp above
body=body.replace('    highp vec2 dir;', '    if (lumaMax - lumaMin < max(0.0312, lumaMax * 0.125)) { gl_FragColor = texColor; return; }\n    highp vec2 dir;',1) if 'lumaMax *' not in body else body
body=body.replace('FXAA_REDUCE_MUL','(1.0 / 8.0)').replace('FXAA_REDUCE_MIN','(1.0 / 128.0)').replace('FXAA_SPAN_MAX','8.0').replace('    return color;','    gl_FragColor = vec4(color.rgb, 1.0);')
shader='precision highp float;\nuniform sampler2D u_tex; uniform highp vec2 u_aaStep;\nvarying highp vec2 v_uv;\nvoid main() {\n'+body
helper='''// FlatOut Android final-backbuffer FXAA adaptation, 2026-11-16.
// Source pin, modifications and dual notices: antialiasing/README.md and upstream/.
'''+notice+'''
static const char* fo2FxaaVS = R"FO2(attribute vec2 a_pos; attribute vec2 a_uv; varying highp vec2 v_uv;
void main(){ gl_Position = vec4(a_pos, 0.0, 1.0); v_uv = a_uv; }
)FO2";
static const char* fo2FxaaFS = R"FO2('''+shader+''')FO2";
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
            std::fprintf(stderr, "[FO2 AA] FXAA shader compile failed: %s\\n", log);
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
                    std::fprintf(stderr, "[FO2 AA] FXAA program link failed: %s\\n", log);
                    glDeleteProgram(program); program = 0;
                }
            }
        }
    }
    for (GLuint shader : shaders) if (shader) glDeleteShader(shader);
    std::fprintf(stderr, program ? "[FO2 AA] FXAA active (postprocess, not MSAA)\\n" : "[FO2 AA] FXAA unavailable; falling back to Off scaler\\n");
    return program;
}
static bool fo2FxaaRequested() {
    const char* mode = std::getenv("FO2_AA");
    return mode && std::strcmp(mode, "fxaa") == 0;
}
'''
(H/'fxaa_helper.h').write_text(helper)
rows=[]
def add(before,after):
 assert s.count(before)==1,(before,s.count(before))
 rows.append(dict(path=rel,before=before,after=after))
anchor='static void scaleBlit(GLuint tex, float bw, float bh, int screenW, int screenH, GLuint& prog, GLint& texLoc, uint32_t frame) {'
add(anchor + '\n    if (!prog) {',helper+'\n'+anchor+''' 
    if (!prog && fo2FxaaRequested()) {
        prog = fo2CreateFxaaProgram();
        if (prog) texLoc = glGetUniformLocation(prog, "u_tex");
    }
    if (!prog) {''')
add('''    glUniform1i(texLoc, 0);
    {''','''    glUniform1i(texLoc, 0);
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
    {''')
add('''    glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
    // L1 + R2:''','''    glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
    if (aaStepLoc >= 0) {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, aaMin);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, aaMag);
    }
    // L1 + R2:''')
(H/'patch.json').write_text(json.dumps(rows,indent=2)+'\n')
print('Created',len(rows),'exact replacements')
# Generate the exact patched scaleBlit unit for the system-GLES probe.
t=s
for row in rows:
 assert t.count(row['before'])==1
 t=t.replace(row['before'],row['after'])
start=t.index('// FlatOut Android final-backbuffer FXAA adaptation, 2026-11-16.')
end=t.index('\n#pragma pop_macro("glEnable")',start)
(H/'probe_scaler.inc').write_text(t[start:end])
