from collections import Counter
from fractions import Fraction as Q
import json,lzma,sys

def key(r):
    return tuple(r[k] for k in ('h','config','stream','frame','expandedDigest'))

def compare(a,b,rat,c):
    scale=b[0][-1]/a[0][-1] if rat else Q(1)
    if all(x*scale==y for u,v in zip(a,b) for x,y in zip(u,v)):
        return 'exactWholeBoundary'
    if c:
        for j in (0,-1):
            if (any(x*b[j][-1]!=y*a[j][-1] for x,y in zip(a[j][:-1],b[j][:-1]))
                    if rat else a[j]!=b[j]):
                return 'unequalCorner'
    return 'unequalProfilesInconclusive'

assert compare([(Q(2),Q(2))],[(Q(3),Q(3))],True,True)=='exactWholeBoundary'
assert compare([(Q(2),Q(2))],[(Q(3),Q(2))],True,True)=='unequalCorner'
with lzma.open(sys.argv[1],'rt') as f:
    baseline=json.loads(next(f))
    if sys.argv[2]=='net':
        baseline=json.loads(next(f))
prior={key(r):r for r in baseline}
assert len(prior)==len(baseline)
counts=Counter()
out=[]
for frame in json.load(sys.stdin):
    old=prior.pop(key(frame))
    assert len(old['associations'])==len(frame['associations'])
    for s,o in zip(frame['associations'],old['associations']):
        controls=s.pop('controls')
        flags=s.pop('closed')
        k=s.pop('seamAxis')
        assert s==o
        nu,nv=(a['nc'] for a in s['axes'])
        d=s['dim']
        pts=[tuple(Q(x) for x in controls[i:i+d]) for i in range(0,len(controls),d)]
        grid=[pts[i:i+nv] for i in range(0,len(pts),nv)]
        assert len(grid)==nu
        for ax in (0,1):
            at,flag=flags[ax]
            clamped,periodic=k[ax]
            c2,p2=k[1-ax]
            if periodic or p2:
                verdict='periodicRefusal'
            elif not clamped:
                verdict='unclampedRefusal'
            else:
                a,b=(grid[0],grid[-1]) if ax==0 else ([q[0] for q in grid],[q[-1] for q in grid])
                verdict=compare(a,b,s['rat'],c2)
            counts[f'{ax}:{int(flag)}:{verdict}']+=1
            out.append([*key(frame),frame['code'],s['surface'],s['nurbs'],ax,at,flag,verdict,s['rat']])
assert not prior
print(json.dumps({'counts':dict(sorted(counts.items())),'rows':out},separators=(',',':')))
