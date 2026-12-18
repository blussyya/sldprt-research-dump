"""Summarize ring vertex comparisons without storing sample coordinates."""
import collections
import hashlib
import json
from pathlib import Path
import sys


def summary(records):
    ratios = collections.defaultdict(lambda: [0, 0, 0])
    zero, ulp = [0] * 4, [0] * 3
    error = collections.defaultdict(float)
    for r in records:
        for name, k in r['counts'].items():
            for i, v in enumerate(k):
                ratios[name][i] += v
        for i, v in enumerate(r['zeroCases']):
            zero[i] += v
        for i, v in enumerate(r['nonExactByFloatSteps']):
            ulp[i] += v
        for name, v in r['maxDoubleMetres'].items():
            error[name] = max(error[name], v)
    return dict(rings=len(records), vertices=sum(r['vertices'] for r in records),
                unique=sum(r['unique'] for r in records), counts=ratios, zeroCases=zero,
                exactRings=sum(r['counts']['cylinder'][0] == r['vertices'] for r in records),
                nonExactByFloatSteps=ulp, maxDoubleMetres=error,
                afterRoundingMetres=max(r['afterRoundingMetres'] for r in records),
                mismatchingComponentMaxMagnitude=max(r['mismatchingComponentMaxMagnitude'] for r in records),
                wrongProbes=sum(r['wrongProbes'] for r in records))


def read(source):
    raw = source.read_bytes()
    data = json.loads(raw)
    by = collections.defaultdict(list)
    for q in data['rows']:
        by[str(q['code'])].extend(r for r in q['checks'] if r)
    all_rows = [r for values in by.values() for r in values]
    return dict(rawSHA256=hashlib.sha256(raw).hexdigest(),
                coverage=data['coverage'], totals=summary(all_rows),
                byCode={c: summary(values) for c, values in by.items() if values})


if __name__ == '__main__':
    print(json.dumps({name: read(Path(arg)) for name,arg in
                     zip(('originalAndHeld', 'net'), sys.argv[1:], strict=True)}, indent=2, sort_keys=True))
