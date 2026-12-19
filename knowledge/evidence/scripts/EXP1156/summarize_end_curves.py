"""Count native end curves recovered from the earlier face planes."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def match(x, family):
    if max(x[k] for k in ('endpoints', 'center', 'axis', 'radius')) > 1e-9:
        return False
    if family == 'ellipse':
        return x['allInside'] and x['projectedSamples'] <= 1e-9
    return max(x['sweep'], x['midpoint']) <= 1e-9


def count(path):
    data = json.loads(lzma.decompress(path.read_bytes()))
    c = Counter()
    families = defaultdict(Counter)
    residual = defaultdict(Counter)
    for q in data:
        for t in q['checked']:
            r = t['result']
            chosen = []
            for a in r.get('arcs', []):
                c['ends'] += 1
                if 'reason' in a:
                    c[a['reason']] += 1
                    continue
                f = a['family']
                s = families[f]
                s['tested'] += 1
                s['opposite'] += any(x.get('oppositeInside', False) or x.get('oppositeMidpoint', 1) <= 1e-9 for x in a['arcs'])
                hits = [x for x in a['arcs'] if match(x, f)]
                if len(hits) != 1:
                    continue
                x, = hits
                s['exact'] += 1
                chosen.append(x['edge'])
                for k in ('endpoints', 'center', 'axis', 'radius', 'sweep', 'midpoint', 'projectedSamples'):
                    if k in x:
                        residual[f][k] = max(residual[f][k], x[k])
            if len(chosen) != 2:
                continue
            c['facesWithBothEnds'] += 1
            all_edges = {*chosen, *(rail[0]['edge'] for rail in r['rails'] if len(rail) == 1)}
            c['oneFourEdgeLoop'] += len(all_edges) == 4 and r['loopSizes'] == [4]
    return dict(totals=c, families=families, maxResidual=residual)


if __name__ == '__main__':
    print(json.dumps({Path(p).name: count(Path(p)) for p in sys.argv[1:]}, indent=1, sort_keys=True))
