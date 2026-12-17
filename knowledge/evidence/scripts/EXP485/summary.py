"""EXP-485. Sum counts without adding distance maxima."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

MAXIMUMS = ('maxNearest', 'maxNonExactF32')


def summarize(paths):
    results = [json.loads(line) for source in paths for line in source.read_text().splitlines()]
    assert len(results) == len({row['sha'] for row in results})
    assert all(not row.get('error') or
               (row['error'] == 'no native vertices' and not row['counts'].get('nonzero'))
               for row in results)

    def counts(rows):
        out = Counter()
        for row in rows:
            out.update({k: v for k, v in row['counts'].items() if k not in MAXIMUMS})
        for key in MAXIMUMS:
            out[key] = max((row['counts'].get(key, 0) for row in rows), default=0)
        out['files'] = len(rows)
        out['zeroOnlyWithoutNativeVertices'] = sum('error' in row for row in rows)
        assert out['nativeCompared'] == out['nonzero']
        return out

    by_code = defaultdict(list)
    for row in results:
        by_code[row['code']].append(row)
    return dict(totals=counts(results), codes={k: counts(v) for k, v in by_code.items()})


if __name__ == '__main__':
    print(json.dumps(summarize([Path(p) for p in sys.argv[1:]]), sort_keys=True, indent=2))
