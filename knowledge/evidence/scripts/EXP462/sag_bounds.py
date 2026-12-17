"""EXP-462. Test a shared chordal-deviation rule on clean full-circle grids."""
from collections import Counter
from pathlib import Path
import json,math,sys

data=[r for p in sorted(Path(sys.argv[1]).glob('*.jsonl')) for r in map(json.loads,p.open())]
assert len(data)==len({r['hash'] for r in data})==1000
counts=Counter()
pairs=[]
counts['inputs']=len(data)
hist=Counter()
for r in data:
    A=r.get('candidates',[])
    counts['filesWithUniformRings']+=bool(A)
    hist.update(x['n'] for x in A)
    C=[v for v in A if v['offCount']==0]
    if any(v['n']<24 for v in C):
        counts['filesWithCleanRingBelow24']+=1
        continue
    if len({(round(v['radius'],9),v['n']) for v in C})<2:
        continue
    counts['atLeastTwoDistinctGridsInTest']+=1
    bounds=[(v['radius']*(1-math.cos(math.pi/v['n'])),
             float('inf') if v['n']==24 else v['radius']*(1-math.cos(math.pi/(v['n']-1))))
             for v in C]
    low=max(a for a,b in bounds)
    high=min(b for a,b in bounds)
    counts['sharedChordBoundPossible']+=low<high
    counts['sharedChordBoundRejected']+=low>=high
    if low<high and r['diagonal']:
        counts['compatibleWithSavedBounds']+=1
        for coef in (0.025,.05):
            choose=[j for j in range(107) if low<=coef*r['diagonal']/(6+1.6*j)<high]
            counts[f'scale{coef}Compatible']+=bool(choose)
            counts[f'scale{coef}Unique']+=len(choose)==1
    examples=[]
    for i,a in enumerate(C):
        for b in C[i+1:]:
            if abs(a['radius']-b['radius'])<=1e-9 and a['n']!=b['n']:
                examples.append([[v['key'],v['radius'],v['n'],v['radMax'],v['zmax']] for v in (a,b)])
    if examples:
        pairs.append([r['hash'],examples])
counts['sameRadiusDifferentSectors']=len(pairs)
print(json.dumps(dict(counts=counts,sectors=hist,sameRadiusPairs=sorted(pairs)),sort_keys=True,indent=2))
