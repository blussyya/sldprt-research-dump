"""Count geometry-only matches before checking the archived child order."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def count(path):
    groups = json.loads(lzma.decompress(path.read_bytes()))
    tally = Counter(groupsWithNativeEdges=len(groups))
    shifts = {n: Counter() for n in (-2, -1, 0, 1, 2)}
    residual = Counter()
    sizes = set()
    for q in groups:
        found = set()
        for t in q['checked']:
            w = t['result']
            if 'reason' in w:
                tally[w['reason']] += 1
                continue
            tally['testedStraightTwoPlaneEdges'] += 1
            m = w['matches']
            if len(m) != 1:
                tally['ambiguous' if m else 'noMatch'] += 1
                tally['ambiguousWithExpectedKey'] += len(m) > 1 and any(v['key'] == t['expected'] for v in m)
                continue
            v, = m
            sizes.add(q['code'])
            tally[v['type']] += 1
            tally['sameIndex'] += v['key'] == t['expected']
            if v['key'] == t['expected']:
                found.add(t['i'])
            for k in ('parallel', 'normalError', 'planeResidual', 'tangent'):
                residual[k] = max(residual[k], v.get(k, 0))
            for n, c in shifts.items():
                i = t['i'] + n
                if 0 <= i < len(q['keys']):
                    c['checked'] += 1
                    c['exact'] += q['keys'][i] == v['key']
        tally['completeGroups'] += len(found) == len(q['keys'])
    return dict(tally=tally, shifts=shifts, maxResidual=residual, saveCodes=sorted(sizes))


if __name__ == '__main__':
    print(json.dumps({Path(p).name: count(Path(p)) for p in sys.argv[1:]}, indent=1, sort_keys=True))
