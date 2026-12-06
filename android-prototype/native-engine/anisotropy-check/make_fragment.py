from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
PORT=ROOT.parent/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
header_path='runtime/d3d9_gles/d3d9_gles_resources.h';cpp_path='runtime/d3d9_gles/d3d9_gles.cpp'
header_before='struct SamplerParamCache {\n    GLint wrapS = -1, wrapT = -1, minF = -1, magF = -1;\n};'
header_after='struct SamplerParamCache {\n    GLint wrapS = -1, wrapT = -1, minF = -1, magF = -1;\n    GLfloat anisotropy = -1.0f;  // Unknown until first real texture apply.\n};'
source=(PORT/cpp_path).read_text();start=source.index('void IDirect3DDevice9GLES::applySamplerParams(');end=source.index('\nvoid IDirect3DDevice9GLES::applyTextures(',start);before=source[start:end]
helper='''// Android launch AF override: real EXT anisotropy, checked on the current render context.
static constexpr GLenum kFo2TextureAnisotropy = 0x84FE;
static constexpr GLenum kFo2MaximumAnisotropy = 0x84FF;
struct Fo2AnisotropyState {
    bool supported = false;
    GLfloat requested = 1.0f, maximum = 1.0f, effective = 1.0f;
};
static const Fo2AnisotropyState& fo2AnisotropyState() {
    static const Fo2AnisotropyState state = [] {
        Fo2AnisotropyState value;
        if (const char* text = std::getenv("FO2_AF")) {
            char* tail = nullptr;
            const long requested = std::strtol(text, &tail, 10);
            if (tail != text && tail && *tail == '\\0' &&
                (requested == 1 || requested == 2 || requested == 4 || requested == 8 || requested == 16))
                value.requested = static_cast<GLfloat>(requested);
            else std::printf("[FO2 AF] Invalid FO2_AF; defaulting to 1x\\n");
        }
        if (!hasGLExtension("GL_EXT_texture_filter_anisotropic")) {
            std::printf("[FO2 AF] Extension unavailable: requested=%.0f effective=1x\\n", value.requested);
            return value;
        }
        GLfloat maximum = 1.0f;
        glGetFloatv(kFo2MaximumAnisotropy, &maximum);
        if (!std::isfinite(maximum) || maximum < 1.0f) {
            std::printf("[FO2 AF] Invalid driver maximum; requested=%.0f effective=1x\\n", value.requested);
            return value;
        }
        value.supported = true;
        value.maximum = maximum;
        value.effective = std::max(1.0f, std::min(maximum, value.requested));
        std::printf("[FO2 AF] requested=%.0fx driver_max=%.1fx effective_limit=%.1fx\\n",
                    value.requested, value.maximum, value.effective);
        return value;
    }();
    return state;
}

'''
old='''    if (c.magF != glMag) { glTexParameteri(t, GL_TEXTURE_MAG_FILTER, glMag); c.magF = glMag; }
}'''
new='''    if (c.magF != glMag) { glTexParameteri(t, GL_TEXTURE_MAG_FILTER, glMag); c.magF = glMag; }
    const Fo2AnisotropyState& af = fo2AnisotropyState();
    if (af.supported) {
        // Preserve deliberately point-filtered textures (pixel UI, masks, etc.).
        const bool filtered = !minPoint && magF != D3DTEXF_POINT && magF != D3DTEXF_NONE;
        const GLfloat wanted = filtered ? af.effective : 1.0f;
        if (c.anisotropy != wanted) {
            glTexParameterf(t, kFo2TextureAnisotropy, wanted);
            c.anisotropy = wanted;
            static std::atomic<bool> reported{false};
            bool expected = false;
            if (filtered && reported.compare_exchange_strong(expected, true)) {
                GLfloat actual = 1.0f;
                glGetTexParameterfv(t, kFo2TextureAnisotropy, &actual);
                std::printf("[FO2 AF] First filtered texture: requested=%.0fx applied=%.1fx target=%x\\n",
                            af.requested, actual, unsigned(t));
            }
        }
    }
}'''
assert before.count(old)==1
cpp_after=helper+before.replace(old,new)
patches=[{'path':header_path,'before':header_before,'after':header_after},{'path':cpp_path,'before':before,'after':cpp_after}]
for row in patches:assert(PORT/row['path']).read_text().count(row['before'])==1,row['path']
(ROOT/'native-engine/anisotropy-patch.json').write_text(json.dumps(patches,indent=2)+'\n')
provenance={'component':'Optional real GLES anisotropy override','source':'flatout2-portmaster@309425a70954afb27c2fb39958369b51b924bfbe','source_files':{row['path']:hashlib.sha256((PORT/row['path']).read_bytes()).hexdigest()for row in patches},'patch_file_sha256':hashlib.sha256((ROOT/'native-engine/anisotropy-patch.json').read_bytes()).hexdigest(),'contract':'Native entry validates --af 1|2|4|8|16 and sets FO2_AF before host/context startup. Default1.','behavior':'Current context extension/max queried lazily on first texture apply. Clamp to finite driver max. Pertexture sentinel ensures first write. Point-filtered textures use1. First filtered GPU parameter readback logged. Missing extension does not call extension parameters.','scope':'Exact replacement fragments only; stage helper and upstream files untouched.'}
Path(__file__).with_name('patch-provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
print('Fragment ready',provenance['patch_file_sha256'])
