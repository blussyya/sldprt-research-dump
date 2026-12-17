"""EXP-339. Count located ranges by last-save code and offset scale."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP200'))
from extend import checked, merge, read

DELTAS = (194, 200, 205, 209, 212, 215, 217, 220, 223, 227,
          229, 233, 235, 238, 241, 244, 251, 255, 258, 260,
          263, 267, 273, 277, 282, 287, 290, 293, 297, 300,
          303, 306, 310, 316, 320, 323, 328, 332, 334, 338)


def main():
    files = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
              for n in DELTAS]
    by_version = defaultdict(Counter)
    by_family = defaultdict(lambda: defaultdict(Counter))
    labels = defaultdict(Counter)

    def count(code, family, scale, rows, expected):
        r = by_version[code]
        r[scale+'Count'] += 1
        r[scale+'Bytes'] += expected
        p = 0
        has_gap = False
        for a, z, label, *_ in rows:
            assert a == p < z <= expected
            p = z
            n = z - a
            if label == 'outside':
                r[scale+'Outside'] += n
                r[scale+'GapCount'] += 1
                by_family[code][scale][family] += n
                has_gap = True
            elif label.lower().endswith('unknown') or label == 'sketch.object':
                r[scale+'ExplicitUnknown'] += n
            labels[scale][label] += n
        r[scale+'WithGaps'] += has_gap
        assert p == expected

    def layer(sha, i, j, start, size):
        key = (sha[:8], i, j)
        for delta in deltas:
            start = merge(start, delta.pop(key, []), size)
        return start

    for sha, (code, container, size, physical, streams) in files.items():
        count(code, container, 'physical', physical, size)
        for i, (kind, n, parts) in enumerate(streams):
            prior = ledger.pop((sha[:8], i))
            count(code, kind, 'extracted', layer(sha, i, None, prior, n), n)
            for j, part in enumerate(parts):
                size = part[4]
                count(code, kind, 'expanded', layer(sha, i, j, part[-1], size), size)
    assert not ledger and all(not delta for delta in deltas)
    totals = sum(by_version.values(), Counter())
    assert totals['physicalCount'] == len(files)
    for scale, values in labels.items():
        assert sum(values.values()) == totals[scale+'Bytes']
    status = json.loads((BASE/'EXP338/counts.json').read_text())
    for scale in ('extracted', 'expanded'):
        assert totals[scale+'Outside'] == status['remainingBytes'][scale]
        assert sum(sum(x[scale].values()) for x in by_family.values()) == totals[scale+'Outside']
    print(json.dumps(dict(totals=totals, versions=by_version, residualByFamily=by_family,
                          labels=labels), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
