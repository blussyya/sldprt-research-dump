"""EXP-527. Read integer fields in the checked topology component bodies."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import lzma
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 264, 266, 199)]
from arrays import inputs, u16, u32
from source_refs import body_width
from short_reference_prefixes import component, KEY, short

NAMES = ('Edge', 'Face', 'Vertex')


def decl(name):
    raw = name.encode()
    return struct.pack('<HHH', 65535, 1, len(raw)) + raw


def bodies(b, w):
    # Literal and short-tag routes independently locate the body; see EXP-264/266.
    found = {}
    for name in NAMES:
        following = decl('mo'+name+'Ref_c')
        for m in re.finditer(re.escape(decl('moComp'+name+'_c')), b):
            a = m.end()+2
            z = a+w
            if not (z+40 <= len(b) and short(u16(b,a-2)) and u16(b,a)==2):
                continue
            for p in (z, z+1):
                t = u16(b,p)
                q = p + (len(following) if t == 65535 else 2)
                if t == 65535 and not b.startswith(following,p):
                    continue
                if not (t >= 0x8000 and q+38 <= len(b) and b[q+20:q+36] == KEY):
                    continue
                expected = (0xffffffff,0xffffffff) if name == 'Vertex' else (1,0)
                if struct.unpack_from('<II',b,q) == expected:
                    found[a] = name
    for m in re.finditer(re.escape(KEY), b):
        q = m.start()-20
        if not (6 <= q and q+38 <= len(b) and short(u16(b,q-2)) and u16(b,q+36)==0):
            continue
        u,v,k = struct.unpack_from('<III',b,q)
        if (u,v) not in ((1,0),(0xffffffff,0xffffffff)) or not 1 <= k <= 38:
            continue
        a = component(b,q,w)
        if a is not None and a not in found:
            found[a] = 'Short reference'
    return found


def main(root, maps, dest):
    by_code = defaultdict(Counter)
    extension = Counter()
    word_values = defaultdict(Counter)
    result = []
    for f in inputs(root,maps):
        d,c = f['sha'],f['version']
        g = by_code[c]
        w = body_width(c)
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b,i = s['data'],s['id']
            for a,route in sorted(bodies(b,w).items()):
                z = a+w
                g['bodies'] += 1
                g['literal'] += route != 'Short reference'
                g['positiveGhostCandidate'] += 0 < u32(b,a+15)
                g['words7And11Equal'] += u32(b,a+7) == u32(b,a+11)
                g['byte6Zero'] += b[a+6] == 0
                g['marker43'] += w > 43 and b[a+43:a+59] == b'\xff'*16
                for off in (19,23,27,31,35,39):
                    word_values[off][u32(b,a+off)] += 1
                if w > 43:
                    ext = tuple(u32(b,a+off) for off in range(59,w,4))
                    extension[c,w,ext] += 1
                if w >= 83:
                    g['field79Present'] += 1
                    g['field79Zero'] += u32(b,a+79) == 0
                    g['field79SaveCode'] += u32(b,a+79) == c
                    g['field79Other'] += u32(b,a+79) not in (0,c)
                    g['shiftMinusFourSaveCode'] += u32(b,a+75) == c
                    g['shiftMinusTwoSaveCode'] += u32(b,a+77) == c
                    g['shiftPlusOneSaveCode'] += u32(b,a+80) == c
                result.append([d,i,c,a,z,route,u32(b,a+15),u32(b,a+79) if w>=83 else None])
    result.sort()
    raw = json.dumps(result,separators=(',',':')).encode()
    dest.write_bytes(lzma.compress(raw,preset=9))
    print(json.dumps(dict(rangesSHA256=hashlib.sha256(raw).hexdigest(),
                          byCode={c:g for c,g in by_code.items() if g},
                          totals=sum(by_code.values(),Counter()),
                          words19to39=word_values,
                          extension=[[c,w,x,n] for (c,w,x),n in sorted(extension.items())]),
                     indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
