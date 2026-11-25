"""Find where an ARM (Thumb-2) PS Vita ELF refers to given strings.

Looks the strings up in the ELF's loaded segments, then finds the code that builds their address:
a MOVW/MOVT pair on one register (the usual form in Vita code) or a 32-bit literal holding it.

usage:
  python -I strrefs.py <elf> <string> [<string> ...]
  python -I strrefs.py <elf> --addr <hex vaddr> [...]     references to addresses instead
"""
import struct
import sys


def segments(d):
    phoff, = struct.unpack_from('<I', d, 0x1C)
    phentsize, phnum = struct.unpack_from('<HH', d, 0x2A)
    out = []
    for i in range(phnum):
        p_type, off, vaddr, _, filesz, _, flags, _ = struct.unpack_from('<8I', d, phoff + i * phentsize)
        if p_type == 1 and filesz:
            out.append((vaddr, off, filesz, flags))
    return out


def to_vaddr(segs, off):
    for vaddr, o, size, _ in segs:
        if o <= off < o + size:
            return vaddr + off - o
    return None


def imm16_t3(hw1, hw2):
    # MOVW/MOVT T3/T1 encoding: imm4:i:imm3:imm8
    return ((hw1 & 0xF) << 12) | (((hw1 >> 10) & 1) << 11) | (((hw2 >> 12) & 7) << 8) | (hw2 & 0xFF)


def refs(d, segs, targets):
    found = {t: [] for t in targets}
    for vaddr, off, size, flags in segs:
        if not flags & 1:  # executable segments only
            continue
        code = d[off:off + size]
        movw = {}  # register -> (vaddr, imm, index)
        n = len(code) // 2
        hws = struct.unpack_from(f'<{n}H', code)
        i = 0
        while i < n - 1:
            h1, h2 = hws[i], hws[i + 1]
            if (h1 & 0xFBF0) == 0xF240 and (h2 & 0x8000) == 0:  # MOVW
                movw[(h2 >> 8) & 0xF] = (vaddr + 2 * i, imm16_t3(h1, h2), i)
            elif (h1 & 0xFBF0) == 0xF2C0 and (h2 & 0x8000) == 0:  # MOVT
                rd = (h2 >> 8) & 0xF
                if rd in movw and i - movw[rd][2] <= 24:
                    value = (imm16_t3(h1, h2) << 16) | movw[rd][1]
                    if value in found:
                        found[value].append(movw[rd][0])
            i += 1
        # literal words (4-byte aligned)
        for j in range(0, len(code) - 3, 4):
            w, = struct.unpack_from('<I', code, j)
            if w in found:
                found[w].append(vaddr + j)
    return found


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    d = open(argv[0], 'rb').read()
    segs = segments(d)
    targets = {}
    if argv[1] == '--addr':
        for a in argv[2:]:
            targets[int(a, 16)] = a
    else:
        for s in argv[1:]:
            pos = d.find(s.encode() + b'\0')
            while pos != -1:
                if pos == 0 or d[pos - 1] == 0:  # the whole string, not a tail of another
                    va = to_vaddr(segs, pos)
                    if va is not None:
                        targets[va] = s
                pos = d.find(s.encode() + b'\0', pos + 1)
    found = refs(d, segs, targets)
    for va, name in targets.items():
        hits = found.get(va, [])
        print(f'{va:#010x} {name!r}: {len(hits)} reference(s) ' + ' '.join(f'{h:#x}' for h in hits[:12]))


if __name__ == '__main__':
    main(sys.argv[1:])
