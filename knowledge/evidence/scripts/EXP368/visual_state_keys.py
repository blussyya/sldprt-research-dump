"""EXP-368. Read the key and name lists at the start of VisualStates."""
import gzip
import hashlib
import json
import re
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 271)]
from display_handle_repeats import declaration, inputs, string
from manager import headers

KEY = declaration('visStateKeyData_c')
HOLDER = declaration('moCompHolder_c')
FEATURE = declaration('moCompFeature_c')
WIDE = b'\xff\xfe\xff'


def keys(b, p, code):
    width = 8 if code == 4400 else 12
    if p < 0 or p + width > len(b):
        return
    if width == 8:
        first, n = struct.unpack_from('<2I', b, p)
        if first:
            return
        mode = 0
    else:
        first, mode, n = struct.unpack_from('<3I', b, p)
    a = p + width
    z = a + 12 * n
    if first not in ((0,) if code == 4400 else (5, 0xffffffff)) or mode not in (0, 1) or not n or z + 4 > len(b):
        return
    rows = tuple(struct.iter_unpack('<3I', b[a:z]))
    if len({r[0] for r in rows}) != n or any(r[2] != 1 for r in rows):
        return
    return a, z, rows


def names(b, p, code):
    if p < 0 or p + 4 > len(b):
        return
    n, = struct.unpack_from('<I', b, p)
    width = 8 if code <= 7000 else 12
    footer = 4 if code <= 4700 else 8
    a = p + 4
    if not n or n > (len(b) - a) // (8 + width):
        return
    rows = []
    for _ in range(n):
        if not b.startswith(WIDE, a + 4):
            return
        try:
            z, value = string(b, a + 4)
        except (AssertionError, IndexError, struct.error, UnicodeError, ValueError):
            return
        if z + width > len(b) or not value:
            return
        key, = struct.unpack_from('<I', b, a)
        owner, word = struct.unpack_from('<2I', b, z)
        if word or (width == 12 and struct.unpack_from('<I', b, z + 8)[0] not in (0, 1)):
            return
        rows.append((a, z, z + width, key, owner))
        a = z + width
    tag = FEATURE if code == 4400 else HOLDER
    if not b.startswith(tag, a + footer):
        return
    if footer == 8 and struct.unpack_from('<I', b, a)[0]:
        return
    if not struct.unpack_from('<I', b, a + footer - 4)[0]:
        return
    return a, a + footer, rows


def views(s):
    b = s['data']
    if s['type'] == 'VisualStates':
        yield None, b
    elif s['type'] == 'VisualStates__ZLB':
        for ix, part in enumerate(s['parts']):
            yield ix, b''.join(zlib.decompress(b[a + 8:z]) for a, z, *_ in part['chunks'])


def main(root, maps, out):
    count = defaultdict(Counter)
    ranges = []
    for f in inputs(root, maps):
        code = f['version']
        c = count[code]
        cfg = set()
        for s in f['streams']:
            if s['type'] == 'CMgrHdr2':
                try:
                    cfg.update(r[4] for r in headers(s['data'], code)[0])
                except (AssertionError, IndexError, struct.error, UnicodeError):
                    pass
        for s in f['streams']:
            for part, b in views(s):
                c['directStreams' if part is None else 'expandedStreams'] += 1
                for h in re.finditer(re.escape(KEY), b):
                    c['declarations'] += 1
                    p = h.end()
                    kt = keys(b, p, code)
                    if kt is None:
                        continue
                    a, z, kr = kt
                    c['keyTables'] += 1
                    c['keyRows'] += len(kr)
                    c['monotoneFirst'] += all(x[0] < y[0] for x, y in zip(kr, kr[1:]))
                    c['shiftedKeyHeading'] += sum(keys(b, p + d, code) is not None for d in (-2, 2))
                    nt = names(b, z, code)
                    if nt is None:
                        continue
                    c['nameTables'] += 1
                    q, u, nr = nt
                    c['expandedNameTables' if part is not None else 'directNameTables'] += 1
                    c['nameRows'] += len(nr)
                    ident = {r[3] for r in nr}
                    c['uniqueNameIds'] += len(ident) == len(nr)
                    c['keysNamed'] += sum(r[1] in ident for r in kr)
                    c['shiftedNameCount'] += sum(names(b, z + d, code) is not None for d in (-2, 2))
                    c['nameRowsOwnerComparable'] += len(nr) if cfg else 0
                    c['nameRowsOwnerInCMgrHdr2'] += sum(r[4] in cfg for r in nr)
                    c['holderCounterFirstZero'] += u - q == 8
                    c['holderCounterPositive'] += 1
                    c['saveCodeAtZero'] += h.start() == 8 and struct.unpack_from('<I', b)[0] == code
                    ranges.append([f['sha'], s['id'], part, code, h.start(), p, a, z, q, u,
                                   [list(r[:3]) for r in nr]])
    raw = json.dumps(sorted(ranges), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    total = Counter()
    for c in count.values():
        total.update(c)
    print(json.dumps(dict(totals=total, byCode=count, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
