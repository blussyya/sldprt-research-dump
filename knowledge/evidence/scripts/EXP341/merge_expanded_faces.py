"""EXP-341. Locate bounds and counted arrays inside compressed display data."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200, 339)]
from extend import checked, merge, plan, read, write
from version_coverage import DELTAS


def main(path):
    files = read(186, 'atlas')
    deltas = [{(d,i,j): rows for d,i,j,rows in checked(n,'delta') if j is not None}
              for n in DELTAS]
    wanted = defaultdict(list)
    unknown = {'legacyPreBoundsArrays', 'pairs', 'firstTriples',
               'secondTriples', 'firstScalars', 'secondScalars'}
    for sha, i, j, code, a, z, limit, spans in checked(340):
        for p, q, kind in spans:
            assert z <= p < q <= limit
            if kind in unknown and kind != 'legacyPreBoundsArrays':
                wanted[sha[:8],i,j].append((p,p+16,'expandedDisplay.arrayHeader',340,('outside',)))
                if q == p+16:
                    continue
                p += 16
            name = 'expandedDisplay.'+kind + ('Unknown' if kind in unknown else '')
            wanted[sha[:8],i,j].append((p,q,name,340,('outside',)))
    result = []
    left, bycode, bylabel = Counter(), Counter(), Counter()
    conflicts = defaultdict(Counter)
    for sha, (code, _, _, _, ss) in files.items():
        for i, (kind, _, parts) in enumerate(ss):
            for j, part in enumerate(parts):
                key = (sha[:8],i,j)
                size = part[4]
                ranges = part[-1]
                for delta in deltas:
                    ranges = merge(ranges,delta.pop(key,[]),size)
                new = plan(ranges,wanted.pop(key,[]),conflicts)
                if new:
                    result.append([*key,new])
                for a,z,label,*_ in new:
                    bycode[code] += z-a
                    bylabel[label] += z-a
                for a,z,kind0,*_ in merge(ranges,new,size):
                    if kind0 == 'outside':
                        left[kind] += z-a
    assert not wanted and all(not delta for delta in deltas)
    prev=json.loads((BASE/'EXP338/counts.json').read_text())['remainingBytes']
    assert prev['expanded'] == sum(left.values()) + sum(bycode.values())
    assert sum(bycode.values()) == sum(bylabel.values())
    result.sort(key=lambda r:r[:3])
    print(json.dumps(dict(deltaSHA256=write(path,result),byCode=bycode,byLabel=bylabel,
                          overlap=conflicts,remainingExpanded=left,
                          remainingBytes=dict(extracted=prev['extracted'],expanded=sum(left.values()))),
                     indent=2,sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
