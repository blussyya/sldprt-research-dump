"""EXP-608. Match the front and body-property copies of display appearances."""
import argparse
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 236, 317, 327, 340, 606)]
from arrays import inputs
from body_property_prefix import PROP, prefix as property_prefix, style
from component_appearance import WIDE, appearance, wide
from display_environment import prefix as common_prefix
from expanded_face_arrays import expansion
from repeated_appearances import prefix as appearance_prefix

KINDS = {'DisplayLists__Zip', 'DisplayLists__ZLB'}
BAD = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def layout(b, a, z, rgb, stats):
    labels = []

    def add(p, q, name):
        if p < q:
            labels.append([p-a,q-a,name])

    def cstring(p, label):
        found = wide(b, p, z)
        if found:
            q, value = found
            if not value or value.isprintable():
                add(p,q,label)
                return q

    if z-a >= 40:
        mode = struct.unpack_from('<I', b, a+16)[0]
        if mode in (0,1):
            add(a,a+16,'prefixUnknown')
            add(a+16,a+20,'mode')
            base = a+40
            if mode == 1:
                v = struct.unpack_from('<2d', b, a+20)
                if v[0] != v[1]:
                    return labels
                add(a+20,a+36,'repeatedDoublesUnknown')
                q = cstring(a+124,'auxiliaryCString')
                if q is None:
                    return labels
                base = q+42
                if b[base:base+4] == b'\x01\0\0\0':
                    base += 4
            end = cstring(base,'propertyCString')
            if end is None:
                return labels
            name = cstring(end+16,'appearanceName')
            if name is None or name+5 > z:
                return labels
            stored = struct.unpack_from('<I', b, name+1)[0]
            stats['appearanceNameWithColorField'] += 1
            if stored == (rgb & 0xffffff):
                stats['packedRGBAgreesWithPrefix'] += 1
                add(name,name+1,'appearanceFlag')
                add(name+1,name+5,'packedRGB')
            else:
                stats['packedRGBDiffersFromPrefix'] += 1
            texture = cstring(name+81,'textureCString') if name+81 < z else None
            detail = cstring(texture+12,'detailCString') if texture else None
            if detail:
                if detail+68 <= z and struct.unpack_from('<2f',b,detail+60) == (90,1):
                    add(detail+60,detail+68,'f32NinetyAndOne')
                    stats['detailsWithNinetyAndOne'] += 1
                    floats = struct.unpack_from('<9f',b,detail+24)
                    stats['detailsWithIdentityNineFloats'] += floats == (1,0,0,0,1,0,0,0,1)
                    for width in (4,8):
                        next_string = wide(b,detail+68+width,z)
                        if next_string and not next_string[1]:
                            cstring(detail+68+width,'tailCString')
                            cstring(next_string[0]+8,'tailNextCString')
                            stats['shortTailCString' if width==4 else 'longTailCString'] += 1
                            break
                else:
                    stats['detailsWithoutNinetyAndOne'] += 1
    return labels


def fill(labels, n):
    p = 0
    out = []
    for a,z,label in sorted(labels):
        assert p <= a < z <= n
        if p < a:
            out.append([p,a,'copiedBodyUnknown'])
        out.append([a,z,label])
        p = z
    if p < n:
        out.append([p,n,'copiedBodyUnknown'])
    return out


def main(root, maps, reader, output):
    stats = Counter()
    widths = defaultdict(Counter)
    rows = []
    for f in inputs(root, maps):
        digest, code = f['sha'], f['version']
        for s in f['streams']:
            if s['type'] not in KINDS:
                continue
            for j, part in enumerate(s['parts']):
                b = expansion(s, part, reader)
                stats['sections'] += 1
                p = b.find(PROP)
                if p < 0 or b.count(PROP) != 1:
                    continue
                try:
                    _, _, q, _ = property_prefix(b,p)
                    _, _, property_body, _, _, t = style(b,q)
                except BAD:
                    continue
                stats['bodyAppearanceCandidates'] += 1
                candidates = []
                for m in re.finditer(re.escape(WIDE), b[:min(p,20000)]):
                    try:
                        v = appearance_prefix(b,m.start())
                    except BAD:
                        continue
                    if not v:
                        continue
                    rgb, _, _, a = v
                    if a >= p or b[a-32:a] != b[t-32:t]:
                        continue
                    if struct.unpack_from('<I',b,property_body)[0] != rgb:
                        continue
                    n = common_prefix(b[a:p],b[t:])
                    if n >= 100:
                        candidates.append((n,a,rgb))
                if not candidates:
                    continue
                n,a,rgb = max(candidates)
                if sum(x[0] == n for x in candidates) != 1:
                    stats['ambiguousCopies'] += 1
                    continue
                assert n <= min(len(b)-t,p-a)
                stats['checkedCopies'] += 1
                stats['nearStreamEnd'] += len(b)-t-n <= 100
                checked_front = appearance(b,a,p)
                checked_back = appearance(b,t,len(b))
                stats['previousAppearanceParserAtBoth'] += bool(
                    checked_front and checked_back
                    and checked_front[0][-1]-a == checked_back[0][-1]-t)
                stats['shiftMatches100Bytes'] += sum(
                    b[a:a+100] == b[t+k:t+k+100] and b[a-32:a] == b[t+k-32:t+k]
                    for k in (-2,-1,1,2))
                left = layout(b,a,a+n,rgb,stats)
                other = layout(b,t,t+n,rgb,Counter())
                assert left==other
                widths['copyBytes'][n] += 1
                widths['remainderBytes'][len(b)-t-n] += 1
                widths['release'][code] += 1
                widths['streamKind'][s['type']] += 1
                fields = fill(left,n)
                for x,y,label in fields:
                    widths['bytesByField'][label] += 2*(y-x)
                rows.append([digest,s['id'],j,code,a,t,n,fields])
    rows.sort(key=lambda x:x[:3])
    raw = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if output:
        output.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(checks=stats,widths=widths,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    for name in ('root','maps','reader'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--out',type=Path)
    args = ap.parse_args()
    main(args.root,args.maps,args.reader,args.out)
