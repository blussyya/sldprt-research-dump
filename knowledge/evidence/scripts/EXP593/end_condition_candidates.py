"""EXP-593. Select active single-extrusion cases and read their sketch planes."""
import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 191, 195, 203, 225, 330, 458)]
from arrays import inputs, u16
from external_document_spans import declaration
from feature_nodes import candidates, features_tag, xml
from manager import headers
from named_scalars import generic
from placements import close, planes, pose

END = re.compile(re.escape(declaration('moEndSpec_c')))
FROM = declaration('moFromEndSpec_c')
PART = re.compile(rb'\x02\x00\x00\x00')
OTHER_FEATURES = {
    'Cut', 'Fillet', 'Chamfer', 'Sweep', 'Shell', 'LinearPattern', 'Mirror', 'Revolution',
    'Draft', 'Hole', 'Thread', 'ReferenceSurface', 'Sketch3D',
}
ERRORS = (AssertionError, IndexError, UnicodeError, ValueError, KeyError, struct.error)


def profile_poses(b, start, stop, code, lw, counts, mode):
    matches = []
    for m in PART.finditer(b, start, stop):
        p = m.start()
        if p < 2 or not 0x8000 <= u16(b, p-2) < 65535:
            continue
        try:
            vals = pose(b, p, code)
        except ERRORS:
            continue
        _, key, _, _, _, matrix, translation, _, z, _ = vals
        counts['bodyCheck'+str(mode)] += 1
        if key not in lw or not close(lw[key][2], matrix) or not close(lw[key][3], translation):
            continue
        matches.append((p, z, key, lw[key][:2]))
    return matches


def depth_nodes(b, tag, code, header):
    stop = b.find(FROM, header+24)
    if stop < 0:
        return []
    nodes = []
    for a, _, p, _, _ in generic(b, tag, code):
        if not header+24 < a < stop:
            continue
        values = []
        for shift in (-2, 0, 2, 4, 6, 8, 10):
            if p+shift+8 > stop:
                continue
            value = struct.unpack_from('<d', b, p+shift)[0]
            if math.isfinite(value) and 0 < value <= 1000:
                values.append([p+shift, shift, value])
        nodes.append(values)
    return nodes


def select(root, maps, extra_sketches=False):
    counts = Counter()
    rows = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        ss = {s['type']: s for s in f['streams']}
        key = ss.get('KeyWords') or ss.get('KeyWords__ZLB')
        mgr = ss.get('CMgrHdr2')
        if not key or not mgr:
            continue
        names = {(int(x.get('id')), x.get('Name')): x.tag for x in xml(key) if x.get('id') and x.get('Name')}
        try:
            selected, = [r[4] for r in headers(mgr['data'], 3400 if code == 3800 else code)[0] if r[3]]
            configuration = re.compile(r'(?:^|/)Config-'+str(selected)+'-')
            lw_stream = next(s for s in f['streams'] if s['type'] == 'Config-N-LWDATA'
                             and configuration.search(s['name']))
            lw = planes(lw_stream, code)
        except (*ERRORS, StopIteration):
            continue
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures' or not configuration.search(s['name']):
                continue
            b = s['data']
            matches = list(END.finditer(b))
            if len(matches) != 1:
                continue
            q = matches[0].end()
            mode, secondary = struct.unpack_from('<II', b, q+16)
            if mode not in (0, 6) or secondary != 0:
                continue
            counts['selected'+str(mode)] += 1
            try:
                tag = features_tag(b)
                objs = [(a, names[k, name]) for a, _, k, name in candidates(b, tag) if (k, name) in names]
            except ERRORS:
                continue
            sketches = [a for a, kind in objs if kind == 'Sketch']
            extrusions = [a for a, kind in objs if kind == 'Extrusion']
            if len(extrusions) != 1 or len(sketches) < 2 or not extra_sketches and len(sketches) != 2:
                continue
            if any(kind in OTHER_FEATURES for _, kind in objs):
                continue
            extrusion = extrusions[0]
            prior = [a for a in sketches if a < extrusion]
            if not prior:
                continue
            sketch = max(prior) if extra_sketches else max(sketches)
            if not sketch < extrusion < q:
                continue
            counts['oneSketchExtrusion'+str(mode)] += 1
            options = profile_poses(b, sketch, extrusion, code, lw, counts, mode)
            if len({r[2] for r in options}) != 1:
                continue
            counts['oneMatchingSketchPose'+str(mode)] += 1
            at, _, plane, (origin, normal) = options[0]
            from_at = b.find(FROM, q+24)
            from_body = b[from_at+len(FROM):from_at+len(FROM)+32] if from_at >= 0 else b''
            baseline = from_body == bytes(28)+b'\xff'*4
            rows.append([sha, f['sha'], code, s['id'], q, mode, at, plane, origin, normal,
                         depth_nodes(b, tag, code, q), baseline])
    return dict(counts=counts, rows=rows)


if __name__ == '__main__':
    print(json.dumps(select(*map(Path, sys.argv[1:])), sort_keys=True))
