"""Use the independent feature index to check typed thread-holder groups."""
from collections import Counter, defaultdict
from pathlib import Path
import base64
import json
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP203'))
from feature_nodes import xml, inputs

MANAGER = b'\xff\xff\x01\x00\x11\x00moCThreadRefMgr_c'
HOLDER = b'\xff\xff\x01\x00\x17\x00moCThreadRefEntHolder_c'
INSTANCE = b'\xff\xff\x01\x00\x1b\x00moCThreadInstRefEntHolder_c'
VIEWS = b'\xff\xff\x01\x00\x16\x00moPrtExplViewManager_c'
THREAD_TYPES = {'孔螺蚊线', '鑽孔螺紋', 'Hole Thread'}


def original(root, maps):
    for part in inputs(root, maps):
        meta = next((s for s in part['streams'] if s['type'].startswith('KeyWords')), None)
        if not meta:
            continue
        names = [(int(x.get('id')), x.tag, x.get('Type', '')) for x in xml(meta) if x.get('id')]
        for stream in part['streams']:
            b = stream['data']
            if stream['type'] != 'Config-N' or MANAGER not in b:
                continue
            a = b.index(MANAGER)
            p = a + len(MANAGER)
            z = b.find(VIEWS, p)
            if z >= 0:
                yield part['sha'], part['version'], stream['id'], p, b[p:z], names


def net(lines, index):
    keys = dict(json.loads(l) for l in index)
    for line in lines:
        h, c, i, a, z, b = json.loads(line)
        if b is not None and h in keys and isinstance(keys[h], list):
            yield h, c, i, a + len(MANAGER), base64.b64decode(b, validate=True), keys[h]


def word(b, p):
    return struct.unpack_from('<I', b, p)[0]


def slot_candidates(b, threads, holes):
    literal = []
    compact = defaultdict(list)
    wanted = re.compile(b'(?=(' + b'|'.join(re.escape(struct.pack('<I', i)) for i in sorted(threads)) + b'))')
    for match in wanted.finditer(b):
        p = match.start()
        feature = word(b, p)
        if p >= len(HOLDER) and b.startswith(HOLDER, p - len(HOLDER)):
            q, kind = p - len(HOLDER), 'literal'
        elif p >= len(INSTANCE) and b.startswith(INSTANCE, p - len(INSTANCE)):
            q, kind = p - len(INSTANCE), 'instance'
        elif p >= 10 and 0x8000 <= (tag := struct.unpack_from('<H', b, p - 2)[0]) < 65535:
            q, kind = p - 2, 'short'
        else:
            continue
        if q < 8:
            continue
        owner, n = struct.unpack_from('<II', b, q - 8)
        record = dict(at=q, featureAt=p, type=kind, feature=feature)
        if kind == 'instance':
            if (owner, n) != (1, 0):
                continue
            record.update(groupAt=q - 8, count=1, owner=None)
        elif owner in holes and 0 < n <= 64:
            record.update(groupAt=q - 8, count=n, owner=owner)
        if kind == 'short':
            compact[tag].append(record)
        else:
            literal.append(record)
    return literal, compact


def counted(b, holders):
    width = word(b, 0)
    groups = []
    for h in sorted(holders, key=lambda x: x['at']):
        if 'count' in h:
            if groups and len(groups[-1]['slots']) != groups[-1]['count']:
                return None
            groups.append(dict(at=h['groupAt'], count=h['count'], owner=h['owner'], slots=[]))
        if not groups or len(groups[-1]['slots']) >= groups[-1]['count']:
            return None
        groups[-1]['slots'].append({k: h[k] for k in ('at', 'featureAt', 'type', 'feature')})
    if not groups or groups[0]['at'] != 4 or len(groups) != width:
        return None
    return groups if len(groups[-1]['slots']) == groups[-1]['count'] else None


def witness(fixtures):
    totals = Counter()
    by_code = defaultdict(Counter)
    records = []
    for h, c, i, a, b, keys in fixtures:
        if not b.startswith(HOLDER, 12):
            continue
        indexed_threads = {id_ for id_, t, typ in keys if t == 'Feature' and typ in THREAD_TYPES}
        holes = {id_ for id_, t, _ in keys if t == 'HoleWizard'}
        assert indexed_threads and holes
        literal, short = slot_candidates(b, indexed_threads, holes)
        all_layouts = [(t, counted(b, literal + s)) for t, s in [(None, [])] + sorted(short.items())]
        layouts = [(t, rows) for t, rows in all_layouts if rows is not None]
        assert len(layouts) == 1
        tag, groups = layouts[0]
        out = by_code[c]
        out['managers'] += 1
        out['groups'] += len(groups)
        out['indexedThreadFeatures'] += len(indexed_threads)
        ids = set()
        for g in groups:
            if g['owner'] is not None:
                out['holeWizardOwners'] += 1
                for d in (-2, 2):
                    out['shiftedOwnerIsHoleWizard'] += word(b, g['at'] + d) in holes
            else:
                out['instanceGroups'] += 1
            for s in g['slots']:
                out['slots'] += 1
                out[s['type']] += 1
                ids.add(s['feature'])
                for d in (-2, 2):
                    out['shiftedChildIsThread'] += word(b, s['featureAt'] + d) in indexed_threads
        out['exactIndexedThreadSet'] += ids == indexed_threads
        records.append(dict(file=h, code=c, stream=i, payloadStart=a, shortTag=tag, rows=groups))
    for v in by_code.values():
        totals.update(v)
    return dict(counts=totals, bySaveCode=by_code, records=sorted(
        records, key=lambda r: (r['file'], r['stream'], r['payloadStart'])))


if __name__ == '__main__':
    with open(sys.argv[3]) as spans, open(sys.argv[4]) as index:
        result = dict(original=witness(original(*map(Path, sys.argv[1:3]))),
                      net=witness(net(spans, index)))
    print(json.dumps(result, indent=1, sort_keys=True))
