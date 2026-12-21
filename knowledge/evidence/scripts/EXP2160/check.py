from pathlib import Path
import json
import lzma
import sys

p=Path(sys.argv[1])/'EXP2157/check.py'
exec(compile(p.read_text().split('old=json.load',1)[0],str(p),'exec'),globals())
old=json.load(lzma.open(sys.argv[2]))
select={(z['h'],r['edge'])for z in old['sources']for r in z['results']}
assert len(select)==974
focus={z['h']for z in old['sources']if z['counts'].get('fullBodyCircleRoster')}
assert len(focus)==83
out=[];count=Counter();by=defaultdict(Counter);bySource=defaultdict(Counter)
for z in json.load(sys.stdin):
 for r in z['rims']:
    key=(z['h'],r['edge'])
    if key not in select:continue
    select.remove(key)
    a=r['source'];M,N,X=[v(a,k)for k in ('centre','normal','x_axis')];R,=v(a,'radius')
    assert R>0 and sq(N)>0
    basis=([F(1),F(0),F(0)],[F(0),F(1),F(0)],[F(0),F(0),F(1)])
    U=next(cross(N,x)for x in basis if any(cross(N,x)));V=cross(N,U)
    assert not (dot(N,U) or dot(N,V) or dot(U,V)) and sq(U)>0 and sq(V)>0
    a0,b0=R*R/sq(U),R*R/sq(V)
    p,q=mul(X,R),mul(cross(N,X),R)
    rawok=bool(sq(p) and sq(q))
    res=[];rec=Counter()
    for u in r['uses']:
        S=u['surface']
        g=evaluate(S,M,N,U,V,a0,b0)
        r1=evaluate(S,M,N,p,q,F(1),F(1)) if rawok else 'singularRawCircle'
        r2=evaluate(S,M,N,p,q,F(1),F(1),True) if rawok else 'singularRawCircle'
        if ortho(N,X):assert g==r1
        if {'axis','x_axis'}<=S['vals'].keys() and ortho(v(S,'axis'),v(S,'x_axis')):
            assert r1==r2
        for a,b in (('geoCircle_geoSupport',g),('rawCircle_geoSupport',r1),('rawCircle_rawSupport',r2)):
            rec[a+'_'+b]+=1;by[S['type']][a+'_'+b]+=1
        res.append(dict(fin=u['fin'],face=u['face'],owner=u['owner'],surface=S['id'],kind=S['type'],
                        geometricCircleGeometricSupport=g,rawCircleGeometricSupport=r1,rawCircleRawSupport=r2))
    count.update(rec);bySource[z['h']].update(rec)
    out.append(dict(source=z['h'],edge=r['edge'],circle=r['circle'],frame=z['expanded'],stream=z['stream'],
                    code=z['code'],storedReferenceOrthogonal=dot(N,X)==0,results=res))
assert not select and len(out)==974
kinds=('geoCircle_geoSupport','rawCircle_geoSupport','rawCircle_rawSupport')
extra={}
for mode in kinds:
    extra[mode]=dict(noNewStrict=sorted(h for h in focus if not bySource[h][mode+'_strictWholeLocusMismatch']),
                     strict=sorted(h for h in focus if bySource[h][mode+'_strictWholeLocusMismatch']))
ks=('geometricCircleGeometricSupport','rawCircleGeometricSupport','rawCircleRawSupport')
sameRows=[(r['source'],r['edge'],u['fin'],u['face'],u['surface']) for r in out for u in r['results']
          if all(u[k]=='strictWholeLocusMismatch' for k in ks)]
sameBodies=sorted({r[0] for r in sameRows}&focus)
assert len(sameRows)==643 and len(sameBodies)==83
print(json.dumps(dict(counts=count,supportTypes=by,focus=extra,results=out,
                      sameStrictUseCount=len(sameRows),sameStrictUseRingOnlyBodies=sameBodies),
                 sort_keys=True,separators=(',',':')))
