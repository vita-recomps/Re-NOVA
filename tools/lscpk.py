"""List or extract the files in a CRI CPK archive (PS Vita games such as Phantasy Star Nova).

Written from the public description of the format: a "CPK " header followed by an @UTF table
(big-endian, columns of typed values), whose TocOffset/ItocOffset point at further @UTF tables
listing the files. Supports unencrypted tables and uncompressed files; files packed with CRI's
CRILAYLA compression are unpacked on extraction.

usage:
  python -I lscpk.py list <archive.cpk> [--grep REGEX]
  python -I lscpk.py extract <archive.cpk> <out dir> [--grep REGEX]
  python -I lscpk.py header <archive.cpk>        the archive's header table
"""
import os
import re
import struct
import sys

TYPES = {0: '>B', 1: '>b', 2: '>H', 3: '>h', 4: '>I', 5: '>i', 6: '>Q', 7: '>q', 8: '>f'}


def unmask(buf):
    """CRI's table mask: each byte XORed with a running multiplier (the publicly documented scheme)."""
    out, m = bytearray(len(buf)), 0x0000655F
    for i, b in enumerate(buf):
        out[i] = b ^ (m & 0xFF)
        m = (m * 0x00004115) & 0xFFFFFFFF
    return bytes(out)


def crilayla(data):
    """Unpack CRI's CRILAYLA compression (the publicly documented backwards LZ scheme)."""
    if data[:8] != b'CRILAYLA':
        return data
    size, comp = struct.unpack_from('<II', data, 8)
    out = bytearray(size + 0x100)
    out[:0x100] = data[0x10 + comp:0x10 + comp + 0x100]  # the first 0x100 bytes are stored raw
    pos = len(data) - 0x100 - 1
    end = 0x100 + size - 1
    pool = left = 0
    done = 0

    def bits(n):
        nonlocal pool, left, pos
        v = got = 0
        while got < n:
            if left == 0:
                pool, left, pos = data[pos], 8, pos - 1
            take = min(left, n - got)
            v = (v << take) | ((pool >> (left - take)) & ((1 << take) - 1))
            left -= take
            got += take
        return v

    while done < size:
        if bits(1):
            ref = end - done + bits(13) + 3
            length = 3
            for w in (2, 3, 5, 8):
                level = bits(w)
                length += level
                if level != (1 << w) - 1:
                    break
            else:
                while True:
                    level = bits(8)
                    length += level
                    if level != 255:
                        break
            for _ in range(length):
                out[end - done] = out[ref]
                ref -= 1
                done += 1
        else:
            out[end - done] = bits(8)
            done += 1
    return bytes(out)


def read_utf(buf):
    """Parse an @UTF table at the start of buf (masked or not): returns (name, [row dicts])."""
    if buf[:4] != b'@UTF':
        buf = unmask(buf)
    if buf[:4] != b'@UTF':
        raise ValueError(f'not an @UTF table: {buf[:4]!r}')
    size = struct.unpack_from('>I', buf, 4)[0]
    t = buf[8:8 + size]
    rows_off, str_off, data_off, name_off = struct.unpack_from('>IIII', t, 0)
    ncols, row_len = struct.unpack_from('>HH', t, 16)
    nrows = struct.unpack_from('>I', t, 20)[0]

    def cstr(off):
        start = str_off + off
        return t[start:t.index(b'\0', start)].decode('utf-8', 'replace')

    def value(typ, pos):
        if typ in TYPES:
            fmt = TYPES[typ]
            return struct.unpack_from(fmt, t, pos)[0], struct.calcsize(fmt)
        if typ == 0xA:
            return cstr(struct.unpack_from('>I', t, pos)[0]), 4
        if typ == 0xB:
            off, n = struct.unpack_from('>II', t, pos)
            return t[data_off + off:data_off + off + n], 8
        raise ValueError(f'unknown column type {typ:#x}')

    cols, pos = [], 24
    for _ in range(ncols):
        flags = t[pos]
        name = cstr(struct.unpack_from('>I', t, pos + 1)[0])
        pos += 5
        storage, typ = flags & 0xF0, flags & 0x0F
        const = None
        if storage == 0x30:  # constant: the value follows the column
            const, n = value(typ, pos)
            pos += n
        cols.append((name, storage, typ, const))
    rows = []
    for r in range(nrows):
        p = rows_off + r * row_len
        row = {}
        for name, storage, typ, const in cols:
            if storage == 0x50:  # per row
                row[name], n = value(typ, p)
                p += n
            elif storage == 0x30:
                row[name] = const
            else:
                row[name] = None
        rows.append(row)
    return cstr(name_off), rows


def table_at(f, offset):
    # each table chunk: 4-byte id, 4 flags, 8-byte size (little endian), then the @UTF table
    f.seek(offset + 8)
    size = struct.unpack('<Q', f.read(8))[0]
    return read_utf(f.read(size))


def files(path):
    with open(path, 'rb') as f:
        if f.read(4) != b'CPK ':
            raise ValueError('not a CPK archive')
        _, hdr = table_at(f, 0)
        h = hdr[0]
        out = []
        toc = h.get('TocOffset') or 0
        if toc:
            _, rows = table_at(f, toc)
            base = min(toc, h.get('ContentOffset') or toc)
            for r in rows:
                name = '/'.join(x for x in (r.get('DirName'), r.get('FileName')) if x)
                out.append({'name': name, 'id': r.get('ID'), 'size': r.get('FileSize'),
                            'extract': r.get('ExtractSize'), 'offset': base + r.get('FileOffset', 0)})
        elif h.get('ItocOffset'):
            _, rows = table_at(f, h['ItocOffset'])
            out.append({'name': f'(ITOC only: {len(rows)} entries, names not stored)', 'id': None,
                        'size': None, 'extract': None, 'offset': None})
        return h, out


def main(argv):
    if len(argv) < 2 or argv[0] not in ('list', 'extract', 'header'):
        sys.exit(__doc__)
    cmd, path = argv[0], argv[1]
    pat = None
    if '--grep' in argv:
        pat = re.compile(argv[argv.index('--grep') + 1], re.I)
    h, entries = files(path)
    if cmd == 'header':
        for k, v in h.items():
            print(f'{k} = {v if not isinstance(v, bytes) else f"<{len(v)} bytes>"}')
        return
    entries = [e for e in entries if not pat or pat.search(e['name'])]
    if cmd == 'list':
        for e in entries:
            comp = '' if e['size'] == e['extract'] else f' (packed, {e["extract"]} unpacked)'
            print(f'{e["size"]:>11} {e["name"]}{comp}')
        print(f'{len(entries)} files', file=sys.stderr)
        return
    out = argv[2]
    with open(path, 'rb') as f:
        for e in entries:
            dest = os.path.join(out, *e['name'].split('/'))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            f.seek(e['offset'])
            with open(dest, 'wb') as o:
                o.write(crilayla(f.read(e['size'])))
    print(f'{len(entries)} files extracted to {out}', file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv[1:])
