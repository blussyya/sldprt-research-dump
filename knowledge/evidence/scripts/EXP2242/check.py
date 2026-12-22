from collections import Counter
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2241/check.py'
exec(compile(p.read_text().split('\nout=[]',1)[0],str(p),'exec'),globals())
old={(r['h'],r['face']):r for r in json.loads((S/'EXP2241/proof.json').read_bytes())['sources']}
out=[]; counts=Counter()
for z in json.load(sys.stdin):
    assert z['status']=='boundedNativeRoster' and z['group']=='net'
    rims={r['edge']:r for r in z['rims']}
    base=dict(h=z['h'],frame=z['expanded'],config=z['config'],code=z['code'],body=z['body'])
    for row in z.get('withheld',[]):
        assert all(j[2]==z['expanded'] for j in row['candidates'])
        out.append(base|row|dict(previousSix=(z['h'],row['face']) in old))
        counts[row['reason']]+=1
    for q in z['planar']:
        assert all(surf==q['plane']['id'] and frame==z['expanded'] for _,surf,frame in q['candidates'])
        row=base|dict(face=q['id'],surface=q['plane']['id'],candidateRimEdges=[i[0] for i in q['candidates']],
           previousSix=(z['h'],q['id']) in old)
        out.append(row)
        def finish(reason):
            row['reason']=reason
            counts[reason]+=1
        L,=q['loops']
        if not L['allFinBacklinks'] or not all(q[k] for k in
             ('allLoopBacklinks','literalLoopEnd','optionalPreviousLinksAgree','shellBodyRoutesAgree')):
            finish('ownerOrLoopRosterNotClosed');continue
        F0=L['fins']
        f=next(j for j,u in enumerate(F0) if u['typedCurve']=='CIRCLE')
        F0=F0[f:]+F0[:f]
        a,x,b,y=F0
        assert [u['typedCurve'] for u in F0]==['CIRCLE','LINE','CIRCLE','LINE']
        row.update(loop=L['id'],loopEdges=[u['edge'] for u in F0])
        if (len({u['edge'] for u in F0})!=4 or len({u['start'] for u in F0})!=4 or
            not all(u['start'] is not None and u['end']==w['start'] for u,w in zip(F0,F0[1:]+F0[:1]))):
            finish('missingNativeCornerIncidence');continue
        O,A,X=[v(q['plane'],k) for k in ('pvec','axis','x_axis')]
        R,=v(q['plane'],'radius')
        if not ortho(A,X) or R<=0:
            finish('cylinderLiteralFrameNotAdmitted');continue
        if not all(rims.get(u['edge'],{}).get('status')=='joined' for u in (a,b)):
            finish('atLeastOneDirectRimPairNotAdmitted');continue
        ar=[arc(rims[u['edge']],u,q,L,O,A,R) for u in (a,b)]
        ln=[generator(u,O,A,R) for u in (x,y)]
        if any(r[1] for r in ar+ln):
            row['failedBoundaryTests']={str(i['edge']):r[1] for i,r in zip((a,b,x,y),ar+ln) if r[1]}
            finish('literalBoundaryWithheld');continue
        P,T,M,U,k=ar[0][0];Q,V,C,W,n=ar[1][0]
        axial=dot(sub(C,M),A)
        if [r[0] for r in ln]!=[(T,Q),(V,P)] or not axial:
            finish('finiteJoinsOrDistinctLevelsWithheld');continue
        if not same_half(U,W):
            finish('oppositeRimsDoNotSelectSameRadialHalf');continue
        low,high=(k,n) if axial>0 else (n,k)
        if not orientations(low,high,q['faceSense'],q['surfaceSense']):
            finish('nativeFaceOrientationWithheld');continue
        assert not orientations(high,low,q['faceSense'],q['surfaceSense'])
        assert not same_half(U,mul(W,-1))
        assert not orientations(low,high,q['faceSense'],dict(zip('+-','-+'))[q['surfaceSense']])
        finish('finiteOrientedHalfCylinder')
assert len(out)==88 and sum(i['previousSix'] for i in out)==6
for i in out:
    if i['previousSix']:
        assert (i['reason']=='finiteOrientedHalfCylinder')==old[i['h'],i['face']]['finiteOrientedHalfCylinder']
print(json.dumps(dict(counts=counts,sources=out),sort_keys=True,separators=(',',':')))
