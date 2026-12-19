"""Compare fixed and originally fitted chord counts on a separate fixture set."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import sys


def read(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def count(data):
    counts = defaultdict(Counter)
    fit = defaultdict(lambda: defaultdict(Counter))
    for q in data:
        for r in q.get('rows', []):
            if 'noFace' in r:
                continue
            for mode, bounded in (('bodyFits', r['box']['bounded']), ('localFits', True)):
                if not bounded:
                    continue
                c = counts[mode]
                c['tested'] += 1
                c['angularFloor'] += r['observed'] == math.ceil(r['angle']/(math.pi/12)-1e-10)
                for fac, hits in r[mode].items():
                    c[fac+'SomeQuality'] += bool(hits['any'])
                    c[fac+'Quality95'] += hits['comesFrom95']
                    for q0 in hits['any']:
                        fit[mode][fac][q0] += 1
    return counts, fit


def main(original, net):
    a, x = count(read(original))
    b, y = count(read(net))
    result = defaultdict(dict)
    for mode, fac in x.items():
        for f, c in fac.items():
            n = max(c.values())
            options = sorted(q for q, v in c.items() if v == n)
            selected = options[0]
            result[mode][f] = dict(selectedQuality=selected, original=n, net=y[mode][f][selected],
                                   allBestOriginalQualities=options)
    print(json.dumps(dict(original=a, net=b, fittedOnce=result), indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
