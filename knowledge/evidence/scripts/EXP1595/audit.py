"""Apply the exact whole-body audit and prove disjoint component boxes."""
from itertools import combinations
from fractions import Fraction as F
import json
from pathlib import Path
import sys

# Only remove the previous stand-alone CLI. Keep its exact audit and controls unchanged.
original=Path(sys.argv[1]).read_text()
assert original.count('\nprint(json.dumps(')==1
exec(compile(original.split('\nprint(json.dumps(')[0],sys.argv[1],'exec'))

def box(points):
    rows=[[F(c) for c in x] for _,x in points]
    return tuple((min(r),max(r)) for r in zip(*rows))

def separate(a,b):
    return [(i,1 if p[1]<q[0] else -1) for i,(p,q) in enumerate(zip(a,b))
            if p[1]<q[0] or q[1]<p[0]]

_a=((0,1),(0,1),(0,1))
assert separate(_a,((F(3,2),2),(0,1),(0,1)))==[(0,1)]
assert not separate(_a,((1,2),(0,1),(0,1)))
assert not separate(_a,((F(1,2),2),(0,1),(0,1)))
assert not separate(_a,_a)

def audit_multi(row):
    if 'parts' not in row:return row
    common={k:row[k] for k in ('h','group','code','config')}
    audited=[{**audit({**common,**r}),'body':r['body'],'counts':r['counts']} for r in row['parts']]
    out={**common,'parts':audited}
    if any(x['status']!='exact embedded whole planar solid' for x in audited):
        return {**out,'status':'not all source bodies independently exact'}
    boxes=[(w['body'],box(w['points'])) for w in row['parts']]
    pairs=[(p,q,separate(A,B)) for (p,A),(q,B) in combinations(boxes,2)]
    if any(not z for _,_,z in pairs):
        return {**out,'status':'body boxes overlap or touch','boxPairs':pairs}
    return {**out,'status':'complete multibody planar solids with disjoint boxes','boxPairs':pairs}

print(json.dumps([audit_multi(r) for r in json.load(sys.stdin)],sort_keys=True,separators=(',',':')))
