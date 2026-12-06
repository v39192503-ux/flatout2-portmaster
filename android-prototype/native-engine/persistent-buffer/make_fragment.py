"""Emit checked exact replacements; never mutate upstream or a build staging tree."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PORT = ROOT / 'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
REL = 'runtime/d3d9_gles/d3d9_gles_resources.h'
original = (PORT / REL).read_text()
helper = (HERE / 'persistent_buffer.h').read_text()
rows = []

def replace(before, after):
    assert original.count(before) == 1, before
    rows.append(dict(path=REL, before=before, after=after))

replace('#include <vector>', '#include <vector>\n#include <atomic>\n#include <ctime>')
replace('inline uint64_t& glesOrphanCount() { static uint64_t n = 0; return n; }',
        'inline uint64_t& glesOrphanCount() { static uint64_t n = 0; return n; }\n' + helper)
for target, member, length, initial, pointer in [
    ('GL_ARRAY_BUFFER', 'm_vbo', 'm_length', 'withData ? m_data.data() : nullptr', 'm_data.data()'),
    ('GL_ELEMENT_ARRAY_BUFFER', 'm_ibo', 'm_length', 'withData ? m_data.data() : nullptr', 'm_data.data()'),
]:
    before = f'        glBufferData({target}, m_length, withData ? m_data.data() : nullptr, (m_usage & D3DUSAGE_DYNAMIC) ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW);'
    after = f'''        if (!(m_usage & D3DUSAGE_DYNAMIC) || !m_persistent.initialize({target}, {member}, m_length, {initial}))
            glBufferData({target}, m_length, withData ? m_data.data() : nullptr, (m_usage & D3DUSAGE_DYNAMIC) ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW);'''
    replace(before, after)
replace('        glesUploadLockedRange(GL_ARRAY_BUFFER, m_length, offset, size, m_data.data(), flags, m_usage, m_use);',
        '''        if (!(flags & D3DLOCK_READONLY) && !m_persistent.upload(m_length, offset, size, m_data.data(), flags, m_use))
            glesUploadLockedRange(GL_ARRAY_BUFFER, m_length, offset, size, m_data.data(), flags, m_usage, m_use);''')
replace('        glesUploadLockedRange(GL_ELEMENT_ARRAY_BUFFER, m_length, m_lockedOffset, m_lockedSize, m_data.data(), m_lockFlags, m_usage, m_use);',
        '''        if (!(m_lockFlags & D3DLOCK_READONLY) && !m_persistent.upload(m_length, m_lockedOffset, m_lockedSize, m_data.data(), m_lockFlags, m_use))
            glesUploadLockedRange(GL_ELEMENT_ARRAY_BUFFER, m_length, m_lockedOffset, m_lockedSize, m_data.data(), m_lockFlags, m_usage, m_use);''')
replace('    mutable GLuint m_vbo = 0;', '    mutable GLuint m_vbo = 0;\n    mutable GlesPersistentBuffer m_persistent;')
replace('    mutable GLuint m_ibo = 0;', '    mutable GLuint m_ibo = 0;\n    mutable GlesPersistentBuffer m_persistent;')

result = original
for row in rows:
    assert result.count(row['before']) == 1
    result = result.replace(row['before'], row['after'])
(HERE / 'patch.json').write_text(json.dumps(rows, indent=2) + '\n')
# Review-only material, not a build staging tree.
(HERE / 'patched-resources.review.h').write_text(result)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(HERE / 'provenance.json').write_text(json.dumps({
    'source': str(PORT.relative_to(ROOT)), 'source_header_sha256': sha(PORT / REL),
    'helper_sha256': sha(HERE / 'persistent_buffer.h'), 'fragment_sha256': sha(HERE / 'patch.json'),
    'specification': 'https://registry.khronos.org/OpenGL/extensions/EXT/EXT_buffer_storage.txt',
    'scope': 'Dynamic vertex/index buffers only; system GLES >=3.1 and EXT_buffer_storage; same GL name retained after success',
    'safety': 'glFinish before DISCARD, plain writes, first NOOVERWRITE each frame, or tracked overlap; READONLY no-write; mapping failure recreates mutable name',
    'replacement_count': len(rows)
}, indent=2) + '\n')
print('Verified exact replacements:', len(rows))
