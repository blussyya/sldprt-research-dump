"""Read the hatch and material fields before the first checked Config-N split."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (179, 183, 191, 203, 330, 580)]
from arrays import inputs
from config import second
from external_document_spans import declaration
from manager import string
from manager_document_and_hatch import HATCH, hatch

MATERIAL = declaration('moMaterial_c')
DENSITY = declaration('moDensityParameter_c')
MODEL = declaration('uoModelData_c')
CURVE = declaration('gcCurvatureObject_c')
PLANE = declaration('moTransRefPlaneData_c')
PATTERN = re.compile(re.escape(HATCH))
CURVATURE = re.compile(re.escape(CURVE))
ERRORS = (AssertionError, IndexError, UnicodeError, ValueError, struct.error)
SHIFTS = (-4, -2, 2, 4)


def hatch_copy(b):
    p = b.find(HATCH)
    if p < 0 or not (s := hatch(b, p+len(HATCH))):
        return None
    end, name = s
    return (name, b[end-4:end+44])


def fields(f, versions):
    c = f['version']
    T = defaultdict(list)
    for s in f['streams']:
        T[s['type']].append(s)
    LW = {s['name'].rsplit('/', 1)[-1].removesuffix('-LWDATA'): hatch_copy(s['data'])
          for s in T['Config-N-LWDATA']}
    CM = hatch_copy(T['CMgr'][0]['data']) if len(T['CMgr']) == 1 else None
    for s in T['Config-N']:
        r = versions[c]
        r['configurations'] += 1
        b = s['data']
        try:
            stop = second(b, struct.unpack_from('<I', b, 14)[0])-4
        except ERRORS:
            continue
        hatch_width = 28 if c < 11000 else 40
        model_width = 18 if c < 4400 else 22 if c < 4700 else 30 if c < 11000 else 34
        LW0 = LW.get(s['name'].rsplit('/', 1)[-1])
        for hh in PATTERN.finditer(b, 18, stop):
            h, y = hh.span()
            r['literalHatchBeforeSplit'] += 1
            a = hatch(b, y)
            if a is None:
                continue
            q, name = a
            m = q+hatch_width
            d0 = m+len(MATERIAL)
            d = d0+len(DENSITY)
            if b[m:d] != MATERIAL+DENSITY or d+34 > stop:
                continue
            if b[d:d+2] != bytes(2) or struct.unpack_from('<i', b, d+10)[0] != -1:
                continue
            if c < 10000:
                v = d+(16 if c < 6000 else 20)
                comment = None
            else:
                try:
                    end, _ = string(b, d+18)
                except ERRORS:
                    continue
                v = end+2
                comment = (d+18, end)
            n = v+9
            n0 = n+len(MODEL)
            if n0 > stop or b[n:n0] != MODEL:
                continue
            rho = struct.unpack_from('<d', b, v)[0]
            if not math.isfinite(rho) or not 0 < rho < 1e6:
                continue
            r['boundedMaterialRecords'] += 1
            r['layout:'+str(v-d)] += 1
            r['nonzeroMaterialFooter'] += b[v+8] != 0
            r['nonzeroNullNode'] += any(b[d:d+2])
            r['shiftedModelTag'] += sum(b[n+j:n0+j] == MODEL for j in SHIFTS)
            r['shiftedMaterialTag'] += sum(b[m+j:d+j] == MATERIAL+DENSITY for j in SHIFTS)
            entries = [
                (h, y, 'hatchClass'), (y, q, 'hatchName'),
                (q, q+28, 'hatchSettingsUnknown'),
                (m, d0, 'materialClass'), (d0, d, 'densityClass'),
                (d, d+2, 'densityNullNode'), (d+2, d+10, 'densityNodeWordsUnknown'),
                (d+10, d+14, 'densityInlineNodeID'),
                (v, v+8, 'densityKgPerCubicMetre'),
                (v+8, n, 'materialFooterUnknown'), (n, n0, 'modelDataClass')]
            if hatch_width == 40:
                entries.append((q+28, m, 'hatchVersionTailUnknown'))
            if comment is None:
                entries.append((d+14, v, 'densityNodeTailUnknown'))
            else:
                entries.extend([(d+14, d+18, 'densityNodeTailUnknown'),
                                (*comment, 'densityCommentCString'),
                                (comment[1], v, 'densityCommentTailUnknown')])
            model_length = stop-n0
            r['modelDistanceEqualsWidth'] += model_length == model_width
            r['modelSplitShiftMatches'] += sum(model_length+j == model_width for j in SHIFTS)
            if model_length == model_width:
                r['modelWidth:'+str(model_width)] += 1
                entries.append((n0, stop, 'modelDataBodyUnknown'))
            plane = []
            for k in CURVATURE.finditer(b, max(18, h-370), h):
                for lead in (48, 52):
                    p = k.end()+lead
                    body = p+len(PLANE)
                    if 129 <= h-body <= 275 and b[p:body] == PLANE:
                        plane.append((body, h))
            if len(plane) == 1:
                pa, pz = plane[0]
                r['planeBoundedAtHatch'] += 1
                entries.append((pa, pz, 'planeBodyUnknown'))
            copies = []
            for role, w in (('lightweight', LW0), ('manager', CM)):
                if w is None:
                    continue
                w_name, data = w
                same = name == w_name
                prefix = b[q:q+28] == data[4:32]
                tail = hatch_width == 40 and b[q:q+40] == data[4:44]
                control = sum(b[q:q+28] == data[4+j:32+j] for j in SHIFTS)
                r[role+'NameCompared'] += 1
                r[role+'NameMatches'] += same
                r[role+'PrefixMatches'] += prefix
                r[role+'TailMatches'] += tail
                r[role+'ShiftedPrefixMatches'] += control
                copies.append([role, same, prefix, tail, control])
            yield [f['sha'][:8], s['id'], c, stop, model_length, copies, sorted(entries)]


def main(root, maps, target):
    counts = Counter()
    by_code = defaultdict(Counter)
    proof = sorted(row for f in inputs(root, maps) for row in fields(f, by_code))
    for q in by_code.values():
        counts.update(q)
    summary = dict(counts=counts, byCode=by_code, rows=proof)
    target.write_bytes(lzma.compress(json.dumps(summary, separators=(',', ':'), sort_keys=True).encode()))
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
