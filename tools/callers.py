"""Who reaches a piece of code in a PS Vita (Thumb-2) ELF: a quick look before a full inventory.

For each address: the function it is in (the nearest preceding PUSH {.., lr}, a heuristic), the
direct calls to that function (BL/BLX), and the places that hold its address (MOVW/MOVT pairs or
32-bit words, as for function tables and vtables, with the Thumb bit set or not).

usage:
  python -I callers.py <elf> <hex addr> [...] [--disasm N]   N instructions of the function shown
"""
import struct
import sys

import capstone

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from strrefs import refs, segments  # noqa: E402


def code_segment(d, segs, va):
    for vaddr, off, size, flags in segs:
        if flags & 1 and vaddr <= va < vaddr + size:
            return vaddr, d[off:off + size]
    raise SystemExit(f'{va:#x} is not in an executable segment')


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    show = 0
    if '--disasm' in argv:
        i = argv.index('--disasm')
        show = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    d = open(argv[0], 'rb').read()
    segs = segments(d)
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    addrs = [int(a, 16) for a in argv[1:]]
    base, code = code_segment(d, segs, addrs[0])
    # one linear pass: function starts (PUSH with LR) and direct calls
    starts, calls = [], {}
    pos = 0
    while pos < len(code) - 1:
        decoded = False
        for ins in md.disasm(code[pos:pos + 0x4000], base + pos):
            decoded = True
            if ins.mnemonic in ('push', 'push.w', 'stmdb') and 'lr' in ins.op_str:
                starts.append(ins.address)
            elif ins.mnemonic in ('bl', 'blx') and ins.op_str.startswith('#'):
                calls.setdefault(int(ins.op_str[1:], 16), []).append(ins.address)
            pos = ins.address + ins.size - base
        if not decoded:
            pos += 2
    starts.sort()
    import bisect
    for a in addrs:
        k = bisect.bisect_right(starts, a) - 1
        fn = starts[k] if k >= 0 else None
        print(f'== {a:#x}: in the function at {fn:#x}' if fn else f'== {a:#x}: no function start found')
        if fn is None:
            continue
        direct = calls.get(fn, []) + calls.get(fn | 1, [])
        held = refs(d, segs, {fn | 1: '', fn: ''})
        ptrs = held.get(fn | 1, []) + held.get(fn, [])
        print(f'   called from ({len(direct)}): ' + ' '.join(f'{c:#x}' for c in direct[:16]))
        print(f'   address held at ({len(ptrs)}): ' + ' '.join(f'{p:#x}' for p in ptrs[:16]))
        if show:
            off = fn - base
            for n, ins in enumerate(md.disasm(code[off:off + show * 4], fn)):
                if n >= show:
                    break
                print(f'     {ins.address:#x}: {ins.mnemonic} {ins.op_str}')


if __name__ == '__main__':
    main(sys.argv[1:])
