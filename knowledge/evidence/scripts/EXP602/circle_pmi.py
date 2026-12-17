"""Compare the two circle-dimension forms with active-configuration PMI."""
import json
import struct
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 191, 192, 193, 195, 203, 214, 537)]
from arrays import arrays, inputs, u16
from dimensions import object_tag
from feature_nodes import candidates, features_tag, xml
from manager import headers, string
from parameters import CONFIG, database
from tolerance_in_sketch_lists import newwalk
from virtual import recover
from circle_dimension_geometry import ERRORS, TOL, radius


def parameter_name(b, start):
    p, _, _ = object_tag(b, start+4)
    return string(b, p+2)[1] if u16(b, p) else ''


def circle_annotations(stream):
    found = defaultdict(set)
    for v in database(stream, Counter())[0].values():
        if b'cadText' not in v or len(v.get(b'dimItems', ())) != 1:
            continue
        item, = v[b'dimItems']
        kind = item.get(b'dimSubType', b'')
        if kind in (b'Radial', b'Diameter'):
            found[v[b'cadText'].decode()].add((float(item[b'value']), bool(item[b'isReferenceOnly'])))
    return found


def main(root, maps):
    counts = defaultdict(Counter)
    totals = Counter()
    for f in inputs(root, maps):
        code = f['version']
        ss = {s['type']: s for s in f['streams']}
        pmi = ss.get('PMISemanticDataDB')
        keys = ss.get('KeyWords') or ss.get('KeyWords__ZLB')
        manager = ss.get('CMgrHdr2')
        if not pmi or not keys or not manager:
            continue
        try:
            active, = [r[4] for r in headers(manager['data'], 3400 if code == 3800 else code)[0] if r[3]]
            annotations = circle_annotations(pmi)
            names = {(int(x.get('id')), x.get('Name')): x.tag for x in xml(keys) if x.get('id') and x.get('Name')}
        except ERRORS+(KeyError,):
            continue
        if not annotations:
            continue
        totals['filesWithCircularPMI'] += 1
        for s in f['streams']:
            match = CONFIG.fullmatch(s['name'])
            if match is None or int(match[1]) != active:
                continue
            b = s['data']
            try:
                owners = sorted((a, n) for a, _, k, n in candidates(b, features_tag(b)) if names.get((k, n))=='Sketch')
            except ERRORS:
                continue
            offsets = [a for a, _ in owners]
            first = list(arrays(b, code))
            extra, _ = recover(b, code, first)
            sketches = sorted(first+[r[0] for r in extra], key=lambda r: r[0])
            for j, (a, z, points, _, arcs, _) in enumerate(sketches):
                stop = sketches[j+1][0] if j+1 < len(sketches) else len(b)
                ix = bisect_left(offsets, a)-1
                if ix < 0 or not arcs or z+38 >= stop or b[z:z+30] != bytes(30) or b[z+30:z+38] == bytes(8):
                    continue
                xy = [struct.unpack_from('<dd', b, r[3]+2) for r in points]
                try:
                    _, groups, _ = newwalk(b, z+30, code, stop)
                except ERRORS:
                    continue
                for _, _, rows in groups:
                    for row in rows:
                        _, decl, at, _, _, _, kind, typ, _, flag, _, handles, _ = row
                        if typ not in (3, 15) or kind not in (None, 'sgCircleDim', 'sgSameCircleDim') or len(handles)!=2:
                            continue
                        slot = handles[0][-1]
                        if slot is None or slot >= len(arcs) or (r:=radius(b, arcs[slot], xy)) is None:
                            continue
                        try:
                            label = parameter_name(b, decl)
                        except ERRORS:
                            continue
                        if not label:
                            continue
                        value = abs(struct.unpack_from('<d', b, at)[0])
                        geometry = 2*r if typ == 15 else r
                        c = counts[f'{typ}/{flag}']
                        for observed, ref_only in annotations.get(label+'@'+owners[ix][1], ()):
                            c['comparisons'] += 1
                            c['savedMatchesPMI'] += abs(value-observed) <= TOL
                            c['arcMatchesPMI'] += abs(geometry-observed) <= TOL
                            c['savedMatchesArc'] += abs(value-geometry) <= TOL
                            c['PMIReferenceOnly'] += ref_only
    print(json.dumps(dict(totals=totals, counts=counts), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
