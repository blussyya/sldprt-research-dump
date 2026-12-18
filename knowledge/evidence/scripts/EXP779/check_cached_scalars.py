from bisect import bisect_right
from collections import Counter, defaultdict
import json
import lzma
import math
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 195, 172, 203, 191)]
from arrays import inputs
from databases import database
from feature_nodes import candidates, features_tag, xml
from manager import headers
from parameters import short

root, maps, mode = sys.argv[1:4]
assert mode in ('original', 'net')
NET = mode == 'net'
file = HERE / 'net-scope.json.xz' if NET else BASE / 'EXP735' / 'original-vector-offsets.json.xz'
with lzma.open(file) as f:
    data = json.load(f)
    data = data if NET else data['rows']

wanted = defaultdict(list)
for d, i, c, a, _, z, *_ in data:
    if 15000 <= c <= 19000 and z - a == 310:
        wanted[d, i].append((c, a))
digests = {d for d, _ in wanted}
counter = defaultdict(Counter)
fields = []
rows = []
fixed = (40, 274, 298)
metric = 1e-12
PATTERN = re.compile(r'^(R|<MOD-DIAM>)?(\d+(?:[.,]\d+)?)(°)?$')


def value_bytes(value):
    return struct.pack('<d', value)


def family(code, subtype, delta):
    late = int(code >= 18000)
    if subtype in ('Angle', 'Radial'):
        if delta == 133 + late:
            return 'short'
        if delta in (167 + late, 239 + late) or (subtype, code, delta) == ('Angle', 19000, 288):
            return 'primary'
    if subtype == 'Diameter':
        if (code <= 17000 and delta == 257) or (code == 19000 and delta == 306):
            return 'primary'
    return None


def pmi_values(stream):
    result = defaultdict(set)
    for d in database(stream, Counter())[0].values():
        if b'cadText' not in d or len(d.get(b'dimItems', [])) != 1:
            continue
        row = d[b'dimItems'][0]
        x = row.get(b'value')
        if isinstance(x, (int, float)) and math.isfinite(x) and x > 1e-9:
            result[d[b'cadText'].decode()].add((row[b'dimSubType'].decode(), x))
    return result


def keyword_type(node, name, x):
    texts = {e.text for e in node.findall('Dimension') if e.get('Name') == name and e.text}
    if len(texts) != 1:
        return None
    match = PATTERN.fullmatch(texts.pop())
    if not match:
        return None
    mark, val, deg = match.groups()
    if bool(mark) == bool(deg):
        return None
    val = val.replace(',', '.')
    precision = 0.5 * 10 ** -len(val.partition('.')[2]) + 1e-10
    scales = (math.pi / 180.,) if deg else (0.001, 0.0254, 0.01, 1.)
    fit = sum(abs(x - float(val) * k) <= precision * k for k in scales)
    if fit != 1:
        return None
    return 'Angle' if deg else 'Radial' if mark == 'R' else 'Diameter'


for f in inputs(Path(root), Path(maps)):
    d, c = f['sha'][:8], f['version']
    if d not in digests:
        continue
    streams = {s['type']: s for s in f['streams']}
    key = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
    source = streams.get('PMISemanticDataDB')
    manager = streams.get('CMgrHdr2')
    if not key or (not NET and (not source or not manager)):
        continue
    if NET:
        active = None
        pmi = None
    else:
        active, = [r[4] for r in headers(manager['data'], c)[0] if r[3]]
        pmi = pmi_values(source)
    nodes = {(int(n.get('id')), n.get('Name')): n for n in xml(key) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i, b = s['id'], s['data']
        q = wanted.get((d, i))
        if not q or (active is not None and not re.fullmatch(rf'(Contents/)?Config-{active}-ResolvedFeatures', s['name'])):
            continue
        wanted.pop((d, i))
        tag = features_tag(b)
        index = sorted((a, n, s) for a, _, n, s in candidates(b, tag) if (n, s) in nodes)
        starts = [v[0] for v in index]

        def owner(at):
            p = bisect_right(starts, at) - 1
            return index[p][1:] if p >= 0 else None

        parameters = {}
        for a, _, offset, name in short(b, tag, c):
            ident = owner(a)
            if ident is None:
                continue
            x, = struct.unpack_from('<d', b, offset)
            if not math.isfinite(x) or x <= 1e-9:
                continue
            if NET:
                subtype = keyword_type(nodes[ident], name, x)
                if subtype is None:
                    continue
            else:
                values = pmi.get(name + '@' + ident[1], ())
                if len(values) != 1:
                    continue
                subtype, value = next(iter(values))
                if abs(x - value) > metric or value_bytes(x) != value_bytes(value):
                    continue
            parameters[offset] = (a, ident, subtype, x)
        for code, a in q:
            assert code == c and a + 310 <= len(b)
            norm = math.hypot(*struct.unpack_from('<3d', b, a))
            assert abs(norm - 1) <= metric
            ident = owner(a)
            got = []
            for delta in (133, 134, 167, 168, 239, 240, 257, 288, 306):
                item = parameters.get(a - delta)
                if item is None or item[1] != ident:
                    continue
                kind = family(c, item[2], delta)
                if kind == 'primary' or (kind == 'short' and not NET):
                    got.append((delta, kind, item))
            if len(got) != 1:
                continue
            delta, kind, (p, _, subtype, x) = got[0]
            expected = value_bytes(x)
            exact = [w for w in fixed if b[a + w:a + w + 8] == expected]
            ctrl = [w + shift for w in fixed for shift in (-4, -2, 2, 4)
                    if b[a + w + shift:a + w + shift + 8] == expected]
            count = counter[subtype, kind]
            count['checked'] += 1
            count['shifted'] += len(ctrl)
            for w in exact:
                count['exact' + str(w)] += 1
                if kind == 'primary' and not NET:
                    role = 'angleValueCopy' if subtype == 'Angle' else 'radialLengthCopy' if subtype == 'Radial' else 'diameterLengthCopy'
                    fields.append([d, i, a + w, a + w + 8, role])
            rows.append([d, i, c, ident[0], p, a - delta, a, subtype, kind, exact, ctrl])
if NET:
    assert not wanted
assert not any(v['shifted'] for v in counter.values())
print(json.dumps(dict(rows=sorted(rows), fields=sorted(fields),
                      by=[[list(k), v] for k, v in sorted(counter.items())]), indent=2, sort_keys=True))
