"""EXP-619. Add direct and expanded visual feature documents."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from coverage import ATLAS_DELTAS, labelled_unknown
from extend import checked, merge, plan, read, write

BASE = Path(__file__).resolve().parent.parent


def main(out):
    atlas = read(186,'atlas')
    ledger = {(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted = defaultdict(set)
    for digest,i,j,kind,_,fields in checked(618):
        assert kind == ('VisualStates' if j is None else 'VisualStates__ZLB')
        key = (digest[:8],i,j)
        wanted[key].update((a,z,'visualFeatureDocument.'+label,618,('outside',))
                           for a,z,label in fields)
    for spans in wanted.values():
        ordered = sorted(spans)
        assert all(a[1]<=z[0] for a,z in zip(ordered,ordered[1:]))
    prior = [{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
             for n in ATLAS_DELTAS if n!=619]
    status = json.loads((BASE/'EXP617/counts.json').read_text())
    deltas = []
    added = defaultdict(Counter)
    conflicts = defaultdict(Counter)
    left = defaultdict(Counter)

    def layer(d,i,j,kind,n,rows):
        key = (d[:8],i,j)
        for dr in prior:
            if patch := dr.pop(key,None):
                rows = merge(rows,patch,n)
        level = 'extracted' if j is None else 'expanded'
        if q := wanted.pop(key,None):
            patch = plan(rows,q,conflicts)
            if patch:
                deltas.append([*key,patch])
                rows = merge(rows,patch,n)
            for a,z,label,*_ in patch:
                added[level][label] += z-a
        left[level][kind] += sum(z-a for a,z,label,*_ in rows if label=='outside')

    for d,(_,_,_,_,streams) in atlas.items():
        for i,(kind,n,parts) in enumerate(streams):
            layer(d,i,None,kind,n,ledger.pop((d[:8],i)))
            for j,pt in enumerate(parts):
                layer(d,i,j,kind,pt[4],pt[-1])
    assert not wanted and not ledger and all(not dr for dr in prior)
    for level in ('extracted','expanded'):
        before = status['remainingBytes'][level]
        assert before == sum(left[level].values()) + sum(added[level].values())
        status['remainingBytes'][level] = sum(left[level].values())
        status[level+'ExplicitUnknown'] += sum(n for name,n in added[level].items()
                                              if labelled_unknown(name))
    status['remainingExpanded'] = {k:n for k,n in left['expanded'].items() if n}
    status['remainingVisualStates'] = left['extracted']['VisualStates']
    result = {k:v for k,v in status.items() if k.startswith('remaining') or k.endswith('ExplicitUnknown')}
    deltas.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    result.update(deltaSHA256=write(out,deltas),byLabel=added,conflicts=conflicts,
                  newBytes={level:sum(d.values()) for level,d in added.items()})
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
