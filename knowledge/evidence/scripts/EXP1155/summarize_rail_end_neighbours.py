"""Compare each predicted endpoint with its native rail endpoint."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def count(path):
    data = json.loads(lzma.decompress(path.read_bytes()))
    c = Counter()
    breakdown = {}
    residual = Counter()
    for q in data:
        for t in q['checked']:
            actual = []
            for r in t['result'].get('rails', []):
                if len(r) != 1:
                    continue
                good = []
                for e in r[0]['ends']:
                    old = e['sourceError'] <= 1e-9
                    c['checked'] += 1
                    c['sharpExact'] += old
                    k, candidate = next(((m, e[m][0]) for m in ('corners', 'arcCorners', 'probes') if len(e[m]) == 1),
                                        ('sharp', {'error': e['sourceError']}))
                    new = candidate['error'] <= 1e-9
                    c['newExact'] += new
                    c['additional'] += new and not old
                    c['regressed'] += old and not new
                    d = breakdown.setdefault(k, Counter())
                    d['exact' if new else 'miss'] += 1
                    d['additional'] += new and not old
                    if not old and not e['probes'] and not e['corners'] and len(e['curves']) == 1:
                        c['unmodifiedCurveTestedOnSharpMiss'] += 1
                        c['unmodifiedCurveExactOnSharpMiss'] += e['curves'][0]['error'] <= 1e-9
                    if new:
                        residual[k] = max(residual[k], candidate['error'])
                    good.append(new)
                actual.append(len(good) == 2 and all(good))
            c['finiteRails'] += sum(actual)
            c['facesWithBothFiniteRails'] += len(actual) == 2 and all(actual)
    return dict(totals=c, byRule=breakdown, maxAcceptedResidualMetres=residual)


if __name__ == '__main__':
    print(json.dumps({Path(p).name: count(Path(p)) for p in sys.argv[1:]}, indent=1, sort_keys=True))
