from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2213/check.py'
exec(compile(p.read_text().split('out=[]',1)[0],str(p),'exec'),globals())
p=S/'EXP2214/polygon.inc'
exec(compile(p.read_text(),str(p),'exec'),globals())

def chart(N,X):
    Y=cross(N,X); r=cross(X,Y)
    return sq(N)>0 and sq(X)>0 and not dot(N,X) and not sq(cross(N,r)) and dot(N,r)>0

def line_reasons(f,O,N):
    a=f.get('line')
    if not a:return ['ownLineOrReciprocalFinWithheld']
    P,T=map(decode,a['points']); A,D=[decode(a[k]) for k in ('org','dir')]
    k=sense(a['curveSense'])*sense(a['finSense'])
    tests=dict(identicalFinPoints=P==T,zeroLineDirection=not sq(D),
        finPointOffPlane=any(dot(sub(p,O),N) for p in (P,T)),
        finPointOffLine=any(sq(cross(sub(p,A),D)) for p in (P,T)),
        lineSenseDiffers=dot(sub(T,P),D)*k<=0)
    return [key for key,val in tests.items() if val]

counts=Counter();out=[];others=[]
for z in json.load(sys.stdin):
    assert z['status']=='boundedNativeRoster' and z['group']=='net'
    base=dict(h=z['h'],frame=z['expanded'],config=z['config'],code=z['code'],body=z['body'])
    for t in z['nonPlanarGeneratorUses']:
        others.append(base|t)
    for row in z['withheld']:
        counts[row['reason']]+=1
        out.append(base|row)
    for q in z['planar']:
        row=base|dict(face=q['id'],via=q['via'],surface=q['plane']['id'])
        out.append(row)
        def result(r):
            row['reason']=r
            counts[r]+=1
        L,=q['loops']; F0=L['fins']
        assert all(any(j['edge']==f['edge'] and j['fin']==f['id'] for f in F0) for j in q['via'])
        row.update(loop=L['id'],edges=[f['edge'] for f in F0])
        if not L['allFinBacklinks'] or not all(q[k] for k in
             ('allLoopBacklinks','literalLoopEnd','optionalPreviousLinksAgree','shellBodyRoutesAgree')):
            result('ownerOrLoopRosterNotClosed');continue
        O,N,X=[v(q['plane'],k) for k in ('pvec','normal','x_axis')]
        if not chart(N,X):
            result('literalPlaneChartNotAdmitted');continue
        why={str(f['edge']):line_reasons(f,O,N) for f in F0 if not line(f,O,N)}
        if why:
            assert all(why.values())
            row['failedLineTests']=why
            result('literalLineOrItsEndpointWithheld');continue
        P=polygon(F0,O,N)
        if P is None:
            result('literalStrictConvexityWithheld');continue
        k=sense(q['faceSense'])*sense(q['surfaceSense'])
        if P[1]*k!=1:
            result('nativeFaceOrientationWithheld');continue
        assert P[1]*-k==-1 and not chart(N,add(X,N))
        row.update(faceSense=q['faceSense'],surfaceSense=q['surfaceSense'],literalUnitAxes=sq(N)==sq(X)==1)
        result('orientedFiniteConvexPlane')
assert sum(len(r['via']) for r in out)+len(others)==122
print(json.dumps(dict(counts=counts,sources=out,otherSurfaceGeneratorUses=others),sort_keys=True,separators=(',',':')))
