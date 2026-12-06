#!/usr/bin/env python3
"""Memory-only adapter for the pinned upstream catalog command.

Usage: python3 -P catalog_compact.py catalog ANALYSIS_PE SEEDS_JSON CATALOG_JSON

Complete per-function CFG construction remains upstream. Only after it returns,
copy every x86 operand field into immutable Python values; this releases ctypes
ownership chains before the next function is discovered. Then
canonicalize identical Instruction objects within one decoder instance. All
seeds, scans, callbacks, alias closure, clamping, and catalog serialization are
unchanged. This module is catalog-only: lifting must rebuild full Capstone detail
with the original run_lift.py lift command. No generator source is edited.
"""
from dataclasses import dataclass
import hashlib
import importlib.util
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT.parent / 'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
EXPECTED_DISASM_SHA256 = 'fdc255869ce4de59e9396c173069d0ce2db00160da1293d0503f7ce9ca3a7e00'
EXPECTED_DRIVER_SHA256 = 'f9a2010b264bf9c3dff0a8694dd6d87a22626eed7323e7f5b28fc43f6ca17244'


@dataclass(frozen=True, slots=True)
class CompactMemory:
    segment: int = 0
    base: int = 0
    index: int = 0
    scale: int = 0
    disp: int = 0


EMPTY_MEMORY = CompactMemory()


@dataclass(frozen=True, slots=True)
class CompactOperand:
    type: int
    value: object
    size: int
    access: int
    avx_bcast: int
    avx_zero_opmask: bool

    @property
    def imm(self):
        return self.value if self.type == 2 else 0

    @property
    def reg(self):
        return self.value if self.type == 1 else 0

    @property
    def mem(self):
        return self.value if self.type == 3 else EMPTY_MEMORY


def compact_operand(operand):
    if isinstance(operand, CompactOperand):
        return operand
    kind = int(operand.type)
    if kind == 1:  # X86_OP_REG
        value = int(operand.reg)
    elif kind == 2:  # X86_OP_IMM, signed value retained exactly
        value = int(operand.imm)
    elif kind == 3:  # X86_OP_MEM
        memory = operand.mem
        value = CompactMemory(int(memory.segment), int(memory.base), int(memory.index),
                              int(memory.scale), int(memory.disp))
    elif kind == 0:  # X86_OP_INVALID has no active union member
        value = 0
    else:
        raise ValueError('Unknown Capstone x86 operand kind; refusing unsafe compaction: %d' % kind)
    return CompactOperand(kind, value, int(operand.size), int(operand.access),
                          int(operand.avx_bcast), bool(operand.avx_zero_opmask))


def compact_function(function):
    if function is not None:
        for block in function.blocks.values():
            for instruction in block.instructions:
                if instruction.operands is not None:
                    instruction.operands = tuple(compact_operand(op) for op in instruction.operands)
    return function


def load_upstream():
    """Load pinned local dependencies, without altering source or global settings."""
    pc = Path(os.environ.get('PCRECOMP', ROOT / 'dependencies/pcrecomp-compatible')).resolve()
    driver_path = PORT / 'scripts/run_lift.py'
    disasm_path = pc / 'tools/disasm/disasm32.py'
    for path, expected in ((driver_path, EXPECTED_DRIVER_SHA256), (disasm_path, EXPECTED_DISASM_SHA256)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('Pinned source changed; re-audit operand consumers before using compact catalog: %s' % path)
    os.environ['PCRECOMP'] = str(pc)
    sys.path[:0] = [str(ROOT / 'local-toolchain/python-deps/capstone-5.0.6'),
                   str(ROOT / 'local-toolchain/python-deps/site')]
    os.environ.setdefault('LIBCAPSTONE_PATH', '/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone')
    spec = importlib.util.spec_from_file_location('_flatout_original_catalog_driver', driver_path)
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    import disasm32
    import capstone
    if Path(disasm32.__file__).resolve() != disasm_path:
        raise RuntimeError('An unexpected disasm32 module was already loaded')
    if capstone.__version__ != '5.0.6':
        raise RuntimeError('Expected the verified local Capstone 5.0.6 bindings')
    return driver, disasm32


def compact_disassembler(base):
    class CompactDisassembler(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Keys retain immutable compact operands for exact identity checks and
            # restoration after upstream's per-round operands=None release.
            self._instruction_pool = {}
            self.compact_instruction_occurrences = 0
            self.compact_operand_restorations = 0

        def disassemble_function(self, start_va, iat_map=None):
            # All memory/index-sensitive CFG work finishes inside super first.
            function = compact_function(super().disassemble_function(start_va, iat_map))
            if function is None:
                return None
            for block in function.blocks.values():
                for index, instruction in enumerate(block.instructions):
                    self.compact_instruction_occurrences += 1
                    # Keep distinct decodes, including any distinct operand values,
                    # separate. A key never contains ctypes or mutable operand data.
                    key = (instruction.address, instruction.size, instruction.bytes,
                           instruction.mnemonic, instruction.op_str, instruction.operands)
                    canonical = self._instruction_pool.get(key)
                    if canonical is None:
                        self._instruction_pool[key] = instruction
                        continue
                    if canonical.operands is None and instruction.operands is not None:
                        # New-round call/callback harvest reads these values again.
                        canonical.operands = instruction.operands
                        self.compact_operand_restorations += 1
                    block.instructions[index] = canonical
            return function
    return CompactDisassembler


def main(argv):
    if len(argv) != 4 or argv[0] != 'catalog':
        raise SystemExit(__doc__)
    driver, disasm = load_upstream()
    driver.Disassembler = compact_disassembler(disasm.Disassembler)
    # Deliberately use the unchanged upstream command for discovery and output.
    driver.cmd_catalog(argv[1], argv[2], argv[3])


if __name__ == '__main__':
    main(sys.argv[1:])
