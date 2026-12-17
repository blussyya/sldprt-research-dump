"""EXP-609. Locate legacy display appearance copies without changing extracted ranges."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from coverage import ATLAS_DELTAS, labelled_unknown
from extend import checked, merge, plan, read, write

BASE = Path(__file__).resolve().parent.parent


def main(out):
    atlas = read(186, 'atlas')
    wanted = {}
    for digest, i, j, _, front, tail, size, fields in checked(608):
        key = (digest[:8], i, j)
        assert key not in wanted
        assert 0 <= front < front+size <= tail
        wanted[key] = [(p+a, p+z, 'legacyDisplayAppearanceCopy.'+label, 608, ('outside',))
                       for p in (front,tail) for a,z,label in fields]
    prior = [
        {(d, i, j): rows for d, i, j, rows in checked(n, 'delta') if j is not None}
        for n in ATLAS_DELTAS if n != 609
    ]
    status = json.loads((BASE/'EXP607/counts.json').read_text())
    deltas = []
    left = Counter()
    by_label = Counter()
    conflicts = defaultdict(Counter)
    for digest, (_, _, _, _, streams) in atlas.items():
        for i, (kind, _, parts) in enumerate(streams):
            for j, part in enumerate(parts):
                key = (digest[:8], i, j)
                size = part[4]
                ranges = part[-1]
                for delta in prior:
                    if patch := delta.pop(key, None):
                        ranges = merge(ranges, patch, size)
                if proposals := wanted.pop(key, None):
                    assert kind in ('DisplayLists__Zip', 'DisplayLists__ZLB')
                    patch = plan(ranges, proposals, conflicts)
                    if patch:
                        deltas.append([*key,patch])
                        for a,z,label,*_ in patch:
                            by_label[label] += z-a
                        ranges = merge(ranges, patch, size)
                left[kind] += sum(z-a for a,z,label,*_ in ranges if label == 'outside')
    assert not wanted and all(not d for d in prior)
    added = sum(by_label.values())
    assert status['remainingBytes']['expanded'] == added + sum(left.values())
    status['remainingBytes']['expanded'] = sum(left.values())
    status['expandedExplicitUnknown'] += sum(n for name,n in by_label.items() if labelled_unknown(name))
    keys = ('remainingBytes', 'expandedExplicitUnknown', 'extractedExplicitUnknown',
            'remainingDisplayLists', 'remainingCMgr', 'remainingDownstreamIdData',
            'remainingResolvedFeatures')
    result = {key:status[key] for key in keys}
    deltas.sort(key=lambda row:row[:3])
    result.update(deltaSHA256=write(out,deltas), byLabel=by_label, conflicts=conflicts,
                  newExpandedBytes=added, remainingExpanded={k:n for k,n in left.items() if n})
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
