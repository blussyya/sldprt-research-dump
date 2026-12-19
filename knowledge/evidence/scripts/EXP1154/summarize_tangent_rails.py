"""Count supported axes and finite tangent rails at a 1 nm limit."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def count(path):
    data = json.loads(lzma.decompress(path.read_bytes()))
    c = Counter(groups=len(data['results']))
    residual = Counter()
    codes = set()
    for q in data['results']:
        for t in q['checked']:
            w = t['result']
            if 'reason' in w:
                c[w['reason']] += 1
                continue
            codes.add(q['code'])
            c['checkedCylinders'] += 1
            c['exactSupport'] += max(w['axisError'], w['radiusError']) <= 1e-9 and w['parallel'] <= 1e-9
            c['positiveTurn'] += w['turn'] > 0
            for n in ('opposite', 'larger', 'smaller'):
                c[n] += w[n] <= 1e-9
            for k in ('axisError', 'radiusError', 'parallel'):
                residual[k] = max(residual[k], w[k])
            hits = 0
            for r in w['rails']:
                c['predictedRails'] += 1
                if len(r) != 1:
                    continue
                c['uniqueRails'] += 1
                residual['railLineDistance'] = max(residual['railLineDistance'], r[0]['distance'])
                if r[0]['endError'] <= 1e-9:
                    hits += 1
                    residual['matchingRailEndDistance'] = max(residual['matchingRailEndDistance'], r[0]['endError'])
            c['exactFiniteRails'] += hits
            c['facesWithBothRailsExact'] += hits == 2
    return dict(archiveScope=data['source']['counts'], native=c, saveCodes=sorted(codes), maxResidual=residual)


if __name__ == '__main__':
    print(json.dumps({Path(p).name: count(Path(p)) for p in sys.argv[1:]}, indent=1, sort_keys=True))
