#!/usr/bin/env python3
"""Optional catalog decode-cache adapter; independent of the active compact v2.

Usage: python3 -P catalog_cached.py catalog ANALYSIS_PE SEEDS_JSON CATALOG_JSON

Cache scope is one immutable PE/32-bit-detail decoder instance. Cached instructions
are used only when their complete bytes match the current read window. A shorter
window always falls back to the unchanged original lazy decoder. Memory operands
remain available during original CFG construction. No discovery logic is changed.
"""
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import catalog_compact as compact
EXPECTED_COMPACT_SHA256 = 'ddc1ac36a78f13c035ad712954caed3a28076f9c43480929a66d6291fc297c81'


def load_upstream():
    if hashlib.sha256((HERE/'catalog_compact.py').read_bytes()).hexdigest() != EXPECTED_COMPACT_SHA256:
        raise RuntimeError('Compact v2 changed; revalidate the decode-cache adapter')
    return compact.load_upstream()


def cached_disassembler(original):
    parent = compact.compact_disassembler(original)

    class CachedDisassembler(parent):
        def __init__(self, *args, **kwargs):
            self._decode_cache = {}
            self.decode_cache_hits = 0
            self.decode_cache_misses = 0
            self.decode_operand_restorations = 0
            super().__init__(*args, **kwargs)

        def disassemble_at(self, va, max_bytes=4096):
            # Same read and window length as upstream, including file truncation.
            data = self.read_bytes(va, max_bytes)
            if data is None:
                return
            offset = 0
            source = None
            try:
                while offset < len(data):
                    current = va + offset
                    remaining = len(data) - offset
                    entry = self._decode_cache.get(current)
                    if entry is not None:
                        instruction, operands = entry
                        matches = instruction.size <= remaining and data[offset:offset+instruction.size] == instruction.bytes
                    else:
                        matches = False
                    if matches:
                        if source is not None:
                            source.close()
                            source = None
                        if instruction.operands is None:
                            instruction.operands = operands
                            self.decode_operand_restorations += 1
                        elif instruction.operands != operands:
                            raise RuntimeError('Unexpected mutation of cached instruction operands')
                        self.decode_cache_hits += 1
                    else:
                        if source is None:
                            # Keep the upstream generator lazy and consume only
                            # instructions requested by this caller. Contiguous
                            # misses reuse it; a cache hit closes unused batches.
                            if self.read_bytes(current, remaining) == data[offset:]:
                                source = super().disassemble_at(current, remaining)
                            else:
                                # Upstream permits an initial raw read to cross a
                                # section boundary, even where read_bytes at the
                                # resulting VA would no longer map. Preserve that
                                # exact initial-window behavior by replaying its
                                # original lazy stream up to our cached prefix.
                                source = super().disassemble_at(va, max_bytes)
                                for skipped in source:
                                    if skipped.address == current:
                                        break
                                else:
                                    return
                                instruction = skipped
                                operands = tuple(compact.compact_operand(op) for op in instruction.operands or ())
                                instruction.operands = operands
                                self._decode_cache[current] = (instruction, operands)
                                self.decode_cache_misses += 1
                                offset += instruction.size
                                yield instruction
                                continue
                        try:
                            instruction = next(source)
                        except StopIteration:
                            return
                        if instruction.address != current:
                            raise RuntimeError('Original decoder returned a non-contiguous instruction')
                        operands = tuple(compact.compact_operand(op) for op in instruction.operands or ())
                        instruction.operands = operands
                        self._decode_cache[current] = (instruction, operands)
                        self.decode_cache_misses += 1
                    offset += instruction.size
                    yield instruction
            finally:
                if source is not None:
                    source.close()
    return CachedDisassembler


def main(argv):
    if len(argv) != 4 or argv[0] != 'catalog':
        raise SystemExit(__doc__)
    driver, original = load_upstream()
    driver.Disassembler = cached_disassembler(original.Disassembler)
    driver.cmd_catalog(argv[1], argv[2], argv[3])


if __name__ == '__main__':
    main(sys.argv[1:])
