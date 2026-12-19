"""Check visual face-reference documents against the local archive and same-configuration features."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
import lzma
import re
import struct
import sys

E = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(E / f'EXP{n}') for n in (177, 183, 191, 198, 203, 268, 302, 327, 368, 370, 371, 374, 618)]
from appearance_tails import probe
from arrays import inputs, u16, u32
from component_face_spans import has_face_prefix, width
from feature_nodes import xml
from keys import keys as key_strings, table as key_table
from manager import headers
from repeated_appearances import appearance, prefix
from root_state_rows import layout
from topology_naming_rows import indexed_seconds
from root_visual_component import STATE, WIDTH, root
from visual_feature_documents import BAD, cstring, independent_feature_pairs
from visual_state_keys import KEY, keys, names, declaration, views

OUTER = {'moCompFace_c': 1, 'moCompSolidBody_c': 0, 'moCompSurfaceBody_c': 0}
ROOT_CLASSES = [declaration(n) for n in (
    'moFaceRef_c', 'moSimpleSurfIdRep_c', 'moFR_c', 'moExtObject_c', 'moCStringHandle_c')]
UNIT_TAG = b'\x05\x80'
TRIPLET = re.compile(rb'\x01\x00\x00\x00[\x01\x02]\x00\x00\x00\x02\x00\x00\x00')
SHIFT = (-4, -2, 0, 2, 4)
CONFIG = re.compile(r'(?:^|/)Config-(\d+)(?:-ResolvedFeatures)?$', re.I)
HEADER = struct.Struct('<4H')
ERROR = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def read_initial_classes(b, code):
    if code <= 4700 or code not in WIDTH or not b.startswith(KEY, 8) or u32(b, 0) != code:
        return
    kt = keys(b, 8 + len(KEY), code)
    nt = kt and names(b, kt[1], code)
    if nt is None:
        return
    r = root(b, nt[1], code)
    if r is None:
        return
    count_pos = r[-1]
    props = declaration('moVisualProperties_c')
    if not b.startswith(props, count_pos):
        return
    p = count_pos + len(props)
    pre = prefix(b, p + 12)
    if pre is None:
        return
    body = appearance(b, pre[-1], len(b))
    if body is None:
        return
    tail = probe(b, body[0][-1], code)
    if tail is None or not b.startswith(STATE, tail[0]):
        return
    q = tail[0] + len(STATE)
    state = layout(b, q)
    if state is None or len(state[2]) != 1 or state[2][0][1] != 6:
        return
    if state[2][0][0] not in {u32(b, x[0]) for x in nt[2]}:
        return
    p = state[1] + 4
    at = p
    for name, sep in OUTER.items():
        tag = declaration(name)
        if b.startswith(tag, p):
            break
    else:
        return
    p += len(tag)
    if not b.startswith(UNIT_TAG, p):
        return
    p += 2 + width(code)
    if sep and b[p:p+1] != b'\0':
        return
    p += sep
    if not b.startswith(ROOT_CLASSES[0], p) or not has_face_prefix(b, p):
        return
    first = p
    p += len(ROOT_CLASSES[0]) + 38
    if not b.startswith(ROOT_CLASSES[1] + b'\0\0' + b''.join(ROOT_CLASSES[2:]), p):
        return
    p += len(ROOT_CLASSES[1]) + 2 + sum(map(len, ROOT_CLASSES[2:]))
    h1 = cstring(b, p)
    if not h1 or not b.startswith(b'\x18\x80', h1[0]):
        return
    h2 = cstring(b, h1[0] + 2)
    if not h2:
        return
    return at, first, h2[0], name, [p, h1[0], h2[0]]


def same_config_pairs(f):
    cfg = defaultdict(set)
    for s in f['streams']:
        if s['type'] == 'CMgrHdr2':
            try:
                for row in headers(s['data'], f['version'])[0]:
                    cfg[row[6]].add(row[4])
            except ERROR:
                continue
    key = next((s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')), None)
    keywords = {(int(x.get("id")), x.get("Name")) for x in xml(key) if x.get("id") and x.get("Name")} if key else set()
    ids = {n for n, _ in keywords}
    valid = defaultdict(set)
    for s in f['streams']:
        m = CONFIG.search(s['name'])
        if m and s['type'] in ('Config-N', 'Config-N-ResolvedFeatures'):
            n = int(m.group(1))
            valid[n].update(independent_feature_pairs({'streams': [s]}, ids))
            if s["type"] == "Config-N-ResolvedFeatures":
                index = indexed_seconds(s["data"], f["version"], keywords)
                valid[n].update((i, t) for i, times in index.items() for t in times)
    return {name: next(iter(ns)) for name, ns in cfg.items() if len(ns) == 1}, valid


def read_surface(b, a, stop, config, valid):
    if a < 0 or a + 26 > stop or HEADER.unpack_from(b, a) != (0x8012, 0, 0x8014, 0x8016):
        return
    if struct.unpack_from('<2H', b, a + 8) != (25, 26):
        return
    p = a + 19
    spans = []
    for _ in range(3):
        entered = cstring(b, p)
        if entered is None or entered[0] > stop:
            return
        q, _ = entered
        spans.append([p, q])
        p = q
    p += 18
    row = cstring(b, p) if p < stop else None
    if row is None or row[0] + 24 > stop:
        return
    q, name = row
    h = q + 12
    sel = h + 8
    cfg = config.get(name)
    scope = cfg is not None
    key = struct.unpack_from('<2I', b, h)
    witness = scope and key in valid[cfg]
    return dict(at=a, spans=spans, configAt=p, configEnd=q, idAt=h, wordAt=sel, end=sel+4,
                config=cfg, pair=list(key), sameConfig=bool(witness))


def table_start(b):
    for a, _, _ in key_strings(b):
        p = a - 4
        if p < 4 or b[p-4:p] != bytes(4):
            continue
        try:
            return p, key_table(b, p)
        except ERROR:
            continue
    return len(b), []


def read_frame(b, p, end, code, c, pairs):
    unit = p + 18
    if p < 0 or unit + 4 > end or not TRIPLET.match(b, p, end):
        return
    if u16(b, unit - 4) != 12 or not 0x8000 <= u16(b, unit - 2) < 65535:
        return
    if not b.startswith(UNIT_TAG, unit):
        return
    a = unit + 2 + width(code)
    if a + 41 > end or b[a:a+1] != b'\0' or not b.startswith(b'\x10\x80', a + 1):
        return
    if code >= 11000 and b[unit+45:unit+61] != bytes([255]) * 16:
        return
    frame = a + 1
    if not has_face_prefix(b, frame):
        return
    p = frame + 40
    found = []
    while p < end:
        row = read_surface(b, p, end, c, pairs)
        if not row:
            break
        found.append(row)
        p = row['end']
    if not found:
        return
    return frame, p, found


def main(fixtures, maps, out, private):
    counts = Counter()
    by = defaultdict(Counter)
    reports = []
    local = []
    seen = set()
    for f in inputs(fixtures, maps):
        h, code = f['sha'], f['version']
        if h in seen:
            continue
        seen.add(h)
        cfg = None
        for s in f['streams']:
            for layer, b in views(s):
                counts['visualStreams'] += 1
                founder = read_initial_classes(b, code)
                if founder is None:
                    continue
                if cfg is None:
                    cfg = same_config_pairs(f)
                counts['initialReplay'] += 1
                by[code]['initialReplay'] += 1
                k, table_rows = table_start(b)
                guards = defaultdict(Counter)
                for m in TRIPLET.finditer(b, founder[2], k):
                    p = m.start()
                    v = read_frame(b, p, k, code, *cfg)
                    if v is None:
                        continue
                    face, end, group = v
                    counts['shortFaceReferences'] += 1
                    by[code]['shortFaceReferences'] += 1
                    good = [x for x in group if x['sameConfig']]
                    spans = [[q['at'], q['end']] for q in good]
                    if not good:
                        counts['framesWithoutSameConfigFeature'] += 1
                    for shift in (-4, -2, 2, 4):
                        guards['shiftFrame'][shift] += bool(read_frame(b, p + shift, k, code, *cfg))
                    counts['simpleSurfaces'] += len(group)
                    by[code]['simpleSurfaces'] += len(group)
                    counts['sameConfigFeature'] += len(good)
                    by[code]['sameConfigFeature'] += len(good)
                    for row in group:
                        a = row['wordAt']
                        local.append(dict(file=h, code=code, stream=s['id'], expanded=layer, group=p,
                                          at=row['at'], keyAt=a, config=row['config'], pair=row['pair'],
                                          sameConfig=row['sameConfig'], words=[struct.unpack_from('<i', b, a + d)[0] for d in SHIFT]))
                        for d in (-4, -2, 2, 4):
                            t = read_surface(b, row['at'] + d, k, *cfg)
                            guards['shiftSurface'][d] += bool(t and t['sameConfig'])
                            cfg_num = row['config']
                            v = struct.unpack_from('<2I', b, row['idAt'] + d)
                            guards['shiftFeature'][d] += cfg_num is not None and v in cfg[1][cfg_num]
                    for row in group:
                        del row['pair']
                    reports.append(dict(file=h, stream=s['id'], code=code, expanded=layer,
                                        initial=list(founder), start=p, face=face, end=end,
                                        boundedRows=spans, rows=group, terminalTableAt=k))
                for group, ct in guards.items():
                    for k, v in ct.items():
                        by[code][f'{group}:{k:+d}'] += v
    result = dict(counts=counts, byCode=by, rows=reports)
    out.write_text(json.dumps(result, sort_keys=True, separators=(',', ':')) + '\n')
    if private:
        private.write_text(json.dumps(dict(rows=local), sort_keys=True, separators=(',', ':')) + '\n')
    print(json.dumps(dict(counts=counts, byCode=by), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ('fixtures', 'maps', 'out'):
        parser.add_argument(n, type=Path)
    parser.add_argument('--private', type=Path)
    args = parser.parse_args()
    main(args.fixtures, args.maps, args.out, args.private)
