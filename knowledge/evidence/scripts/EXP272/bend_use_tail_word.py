"""EXP-272. Compare saved bend-line point words with the sketch trailer."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 196, 203)]
from arrays import arrays, u16, u32
from feature_nodes import candidates, features_tag, inputs, string
from point_uses import bend, uses


def main(root, maps, dest):
    counts = defaultdict(Counter)
    by_code = defaultdict(Counter)
    rows = []
    repeat = defaultdict(list)
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            i, b = s['id'], s['data']
            nodes = list(candidates(b, features_tag(b)))
            for a, z, points, lines, arcs, _ in arrays(b, code):
                na, nz, ident, label = next((r for r in reversed(nodes) if r[1] <= a),
                                            (0, 0, 0, ''))
                named = bend(b, a, nz, label)
                c = counts['bend' if named else 'other']
                if z+220 > len(b) or b[z:z+38] != bytes(38):
                    c['skippedOtherTail'] += 1
                    continue
                c['compared'] += 1
                off = 188 if code <= 9000 else 192
                tail = u32(b, z+off)
                words = [u16(b, r[3]+20) for r in points]
                total = sum(words)
                rem = 2*(tail-1)-total
                c['tailAtHalfPlusOne'] += rem == 0
                c['shiftedTailAtHalfPlusOne'] += 2*(u32(b, z+off+4)-1) == total
                if not named:
                    continue
                g = by_code[code]
                first = z+(142 if code <= 9000 else 146)
                assert b[first:first+3] == bytes.fromhex('fffeff')
                after, label_after = string(b, first)
                assert label_after == '' and after+42 == z+off
                c['counter42BytesAfterEmptyCString'] += 1
                max_id=[max((u32(b, r[1]+delta) for r in fam),default=0)
                        for fam,delta in ((points,6),(lines,4),(arcs,4))]
                idx = z+(74 if code <= 9000 else 78)
                for j,key in enumerate(('pointId', 'lineId', 'arcId')):
                    c[key+'WordNextAfterMax'] += u32(b,idx+4*j) == max_id[j]+1
                g['compared'] += 1
                g['tailAtHalfPlusOne'] += rem == 0
                g['points'] += len(points)
                try:
                    active, flagged = uses(b, z, code, points, lines, arcs)
                except (AssertionError, IndexError, struct.error):
                    c['couldNotCompareUses'] += 1
                    continue
                c['tailAtHalfActiveUsesPlusOne'] += 2*(tail-1) == sum(active.values())
                c['tailAtHalfActiveAndFlaggedPlusOne'] += 2*(tail-1) == sum(active.values())+sum(flagged.values())
                c['mismatchArrays'] += any(x != active[j] for j, x in enumerate(words))
                c['halfPlusOneInMismatchArrays'] += rem == 0 and any(x != active[j] for j, x in enumerate(words))
                c['sameWordAtEveryPoint'] += len(set(words)) == 1
                masked = bytearray(b[a:z])
                for r in points:
                    at = r[3]+20-a
                    masked[at:at+2] = bytes(2)
                signature = hashlib.sha256(masked).hexdigest()
                row = [d, i, code, a, z, z+off, ident, tail, total, rem, signature]
                rows.append(row)
                repeat[d, i, ident, signature].append(row)
    pairs = []
    for rr in repeat.values():
        for x, y in zip(rr, rr[1:]):
            if x[8] == y[8]:
                continue
            pairs.append([x[0][:8], x[1], x[3], y[3], x[8], y[8], x[7], y[7], x[9], y[9]])
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(counts=counts, byCode=by_code, pairs=pairs,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
