"""Check external-face prefixes and frame sizes."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 203, 268, 302)]
from arrays import inputs
from component_face_spans import FACE, SENTINELS, WRAPPER, width
from topology_naming_rows import naming

REF = bytes.fromhex('ffff01001100') + b'moSingleFaceRef_w'


def tag(b, a, literal):
    if b.startswith(literal, a):
        return a + len(literal), 'declared'
    if 0x8000 <= struct.unpack_from('<H', b, a)[0] < 0xffff:
        return a + 2, 'short'
    return a, 'unread'


def shape(b, at, code):
    root, wrapper = tag(b, at + len(REF), WRAPPER)
    t, check = struct.unpack_from('<HH', b, root)
    base = root + 2 + width(code)
    results = []
    if wrapper != 'unread' and 0x8000 <= t < 0xffff and check == 2:
        for delta in (1, 9, 12):
            a = base + delta
            p, kind = tag(b, a, FACE)
            if kind == 'unread' or b[a-1] != 0 or b[p+20:p+36] != SENTINELS or b[p+36:p+38] != bytes(2):
                continue
            if struct.unpack_from('<II', b, p) != (1, 0):
                continue
            results.append((base, delta, p, kind, naming(b, p+38), struct.unpack_from('<I', b, p+8)[0]))
    return wrapper, results


def main(root, maps, frame_path, summary_path):
    c = Counter()
    by = Counter()
    records, frames = [], []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            selected = [q for q in s['parts'] if q['kind'] in ('plain','partition') and q['mode']=='frame']
            for hit in re.finditer(re.escape(REF), b):
                at = hit.start()
                c['literalReferences'] += 1
                options = [q for q in selected if 0 < q['start']-at < 1400]
                if len(options) != 1:
                    c[f'nearbyFrameCount.{len(options)}'] += 1
                    continue
                q = options[0]
                a, e = q['start'], q['end']
                size = struct.unpack_from('<I', b, a-5)[0]
                c['frameSizePlusOne'] += size == e-a+1 and b[a-1] == 0
                c['widthWithoutLeadingByte'] += size == e-a
                c['shiftedSizeWord'] += sum(struct.unpack_from('<I',b,a+p)[0] == e-a+1 for p in (-6,-4))
                wrapper, found = shape(b, at, code)
                c['uniquelyReadFacePrefix'] += len(found) == 1
                if len(found) == 1:
                    base, off, p, form, first, kind = found[0]
                    by[code,off,form] += 1
                    c['firstNamingRow'] += first is not None
                else:
                    base=off=p=kind=first=None
                    form='unread'
                frames.append([d,s['id'],code,s['name'],at,q])
                records.append([d[:8],s['id'],code,at,a,e,wrapper,form,base,p,kind,off,size,first])
    frame_path.write_text(json.dumps(sorted(frames),separators=(',',':'))+'\n')
    summary_path.write_text(json.dumps(dict(counts=c, byRelease=[[list(k),v] for k,v in sorted(by.items())],
                                            rows=sorted(records)),sort_keys=True,indent=2)+'\n')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
