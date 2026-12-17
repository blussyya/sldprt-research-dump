"""EXP-602. Check the saved circle value against the indexed arc geometry."""
import hashlib
import json
import lzma
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 192, 193, 537)]
from arrays import arrays, inputs, u16
from tolerance_in_sketch_lists import newwalk
from virtual import recover

TOL = 1e-9  # metres
ERRORS = (AssertionError, IndexError, ValueError, UnicodeError, struct.error)


def radius(b, arc, points):
    left, right = struct.unpack_from('<HH', b, arc[3])
    centre = u16(b, arc[2])
    if max(left, right, centre) >= len(points):
        return None
    r, s = (math.dist(points[i], points[centre]) for i in (left, right))
    if r > TOL and abs(r-s) <= TOL:
        return r


def main(root, maps, target):
    counts = defaultdict(Counter)
    codes = defaultdict(Counter)
    max_errors = defaultdict(float)
    out = []
    totals = Counter()
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            first = list(arrays(b, code))
            extra, _ = recover(b, code, first)
            sketches = sorted(first+[row[0] for row in extra], key=lambda r: r[0])
            for j, (_, z, points, _, arcs, _) in enumerate(sketches):
                stop = sketches[j+1][0] if j+1 < len(sketches) else len(b)
                if not arcs or z+38 >= stop or b[z:z+30] != bytes(30) or b[z+30:z+38] == bytes(8):
                    continue
                try:
                    _, groups, _ = newwalk(b, z+30, code, stop)
                except ERRORS:
                    continue
                totals['closedSketchesWithArcs'] += 1
                xy = [struct.unpack_from('<dd', b, r[3]+2) for r in points]
                for _, _, rows in groups:
                    for row in rows:
                        start, _, at, header, _, _, kind, typ, _, flag, _, handles, _ = row
                        if typ not in (3, 15) or kind not in (None, 'sgCircleDim', 'sgSameCircleDim'):
                            continue
                        key = f'{typ}/{flag}'
                        c = counts[key]
                        c['candidateCircleRecords'] += 1
                        if len(handles) != 2 or handles[0][-1] is None or handles[0][-2] not in (None, 'sgArcHandle'):
                            continue
                        slot = handles[0][-1]
                        if slot >= len(arcs) or (r:=radius(b, arcs[slot], xy)) is None:
                            continue
                        value = abs(struct.unpack_from('<d', b, at)[0])
                        if not TOL < value < 10000:
                            continue
                        c['compared'] += 1
                        c['declared'] += kind is not None
                        c['secondHandleEmpty'] += handles[1][-1] is None
                        scale = 2 if typ == 15 else 1
                        error = abs(r*scale-value)
                        fit = error <= TOL
                        c['matches'] += fit
                        c['oppositeFactorMatches'] += abs(r*(3-scale)-value) <= TOL
                        codes[code][key+'Compared'] += 1
                        codes[code][key+'Matches'] += fit
                        if fit:
                            max_errors[key] = max(max_errors[key], error)
                        for sh in (-1, 1):
                            offset = slot+sh
                            if 0 <= offset < len(arcs):
                                other = radius(b, arcs[offset], xy)
                                if other is not None and abs(other-r)*scale > TOL:
                                    c[f'distinctSlot{sh}'] += 1
                                    c[f'shiftedSlot{sh}Matches'] += abs(other*scale-value) <= TOL
                        if flag == 0 and fit:
                            name = 'radiusMetres' if typ == 3 else 'diameterMetres'
                            out.append([sha, s['id'], [[at, at+8, name]]])
    raw = json.dumps(sorted(out), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(stats=totals, counts=counts, byCode=codes,
                          maxMatchingResidualMetres=max_errors,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
