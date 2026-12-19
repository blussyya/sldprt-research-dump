"""Read four edge-name frames from each counted compound child edge."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 203, 1142)]
from arrays import inputs
from feature_nodes import xml
from read_first_named_chamfer_group import MARK, ER

HEADER = struct.Struct('<3I')
NAME = struct.Struct('<4H3I')


def frames(b, marker, known):
    first = marker + 18
    f = {}
    for at in range(first, min(first+85, len(b)-NAME.size+1)):
        tag, ctx, fr, doc, owner, stamp, key = NAME.unpack_from(b, at)
        if not (0x8000 <= tag < 0xffff and ctx < 0x7fff and
                0x8000 <= fr < 0xffff and 0 < doc < 0x7fff):
            continue
        if owner in known and stamp and key < 200000:
            f[at] = (fr, doc, owner, stamp, key)
    r = [(first,)] if first in f else []
    for _ in range(3):
        r = [(*path, nxt) for path in r for step in (20, 24, 28)
             if (nxt := path[-1]+step) in f and f[nxt][:2] == f[first][:2]]
    if len(r) == 1:
        return [[at, *f[at][2:]] for at in r[0]]


def edge_header(b, p):
    return p >= 22 and HEADER.unpack_from(b, p-20) == (1, 0, 4) and (
        b[p-20-len(ER):p-20] == ER or 0x8000 <= struct.unpack_from('<H', b, p-22)[0] < 0xffff)


def sibling(b, at):
    # The next tag is 24 to 44 bytes after the previous fourth name.
    r = []
    for m in MARK.finditer(b, at+42, min(at+86, len(b))):
        marker = m.start()
        q = marker - 20
        if not edge_header(b, marker):
            continue
        width = len(ER) if b[q-len(ER):q] == ER else 2
        stride = q-width-at
        if stride in (24, 28, 32, 36, 40, 44):
            r.append((marker, stride))
    if len(r) == 1:
        return r[0]


def main(root, maps, scope):
    by_part = defaultdict(list)
    for g in json.loads(scope.read_text())['groups']:
        by_part[g['file']].append(g)
    groups, owners = [], {}
    counts = Counter()
    for f in inputs(root, maps):
        if not (jobs := by_part.pop(f['sha'], [])):
            continue
        index = next(s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB'))
        known = {int(x.get('id')) for x in xml(index) if x.get('id') and x.get('Name')}
        for g in jobs:
            stream = next(s for s in f['streams'] if s['id'] == g['stream'])
            b = stream['data']
            marker = g['firstMarkerAt']
            r = []
            for j in range(g['count']):
                if not edge_header(b, marker):
                    break
                if not (names := frames(b, marker, known)):
                    break
                body = marker - 20
                literal = b[body-len(ER):body] == ER
                tag_at = body - (len(ER) if literal else 2)
                edge = dict(at=marker, roleNames=names, body=body, tagAt=tag_at, literalTag=literal)
                r.append(edge)
                if j+1 == g['count']:
                    break
                if not (nxt := sibling(b, names[-1][0])):
                    break
                marker, stride = nxt
                edge.update(nextMarker=marker, lastFrameToNextTag=stride)
            g = {k: g[k] for k in ('file', 'stream', 'code', 'parent', 'owner', 'countAt', 'count')}
            groups.append(dict(**g, rows=r))
            counts['groups'] += 1
            counts['completeNameRuns'] += len(r) == g['count']
            counts['countedEdges'] += g['count']
            counts['namePaths'] += len(r)
            if not r:
                continue
            key = g['file'], g['stream'], g['owner']
            owner = owners.setdefault(key, {k: g[k] for k in ('file', 'stream', 'code', 'owner')})
            owner.setdefault('rows', []).extend(r)
    assert not by_part
    for owner in owners.values():
        r = owner['rows']
        assert len(r) == len({x['at'] for x in r})
        owner['rows'] = sorted(r, key=lambda x: x['at'])
    return dict(counts=counts, groups=groups, rows=list(owners.values()))


if __name__ == '__main__':
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=1))
