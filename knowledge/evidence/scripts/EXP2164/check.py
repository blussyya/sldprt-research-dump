from pathlib import Path
from collections import Counter,defaultdict
import json
import lzma
import sys

S=Path(sys.argv[1])
p=S/'EXP2163/check.py'
exec(compile(p.read_text().split('counts=defaultdict(Counter)',1)[0],str(p),'exec'),globals())
assert len(need)==309
prior=json.load(lzma.open(S/'EXP2163/proof.json.xz'))
want={tuple(z['key']):z for z in prior['results']}
assert len(want)==309
ringBodies=set(json.load(lzma.open(S/'EXP2160/proof.json.xz'))['sameStrictUseRingOnlyBodies'])
count=Counter();families=defaultdict(Counter);out=[]
excluded=set();radiusBody=set();planeBody=set()

def difference(x,y):
    return (x[0]-y[1],x[1]-y[0],x[2] and y[3],x[3] and y[2])

def product(x,y):
    a=[(x[i]*y[j],x[i+2] and y[j+2])for i in (0,1)for j in (0,1)]
    if check_contains(x,F(0)) or check_contains(y,F(0)):
        a.append((F(0),True))
    lo=min(q for q,_ in a);hi=max(q for q,_ in a)
    return (lo,hi,any(q==lo and t for q,t in a),any(q==hi and t for q,t in a))

def add_iv(x,y):
    return (x[0]+y[0],x[1]+y[1],x[2] and y[2],x[3] and y[3])

def intersect(x,y):
    l=max(x[0],y[0]);h=min(x[1],y[1])
    a=check_contains(x,l) and check_contains(y,l)
    b=check_contains(x,h) and check_contains(y,h)
    assert l<h or l==h and a and b
    return (l,h,a,b)

def scale_cell(x,k):
    a,b,c,d=x
    assert k
    return (a*k,b*k,c,d) if k>0 else (b*k,a*k,d,c)

for z in json.load(sys.stdin):
 for r in z['rims']:
  for u in r['uses']:
    k=(z['h'],r['edge'],u['fin'],u['face'])
    if k not in want:continue
    q=want.pop(k);ref=need.pop(k);K0=u['surface'];C0=r['source'];kind=q['type']
    assert q['frame']==z['expanded'] and K0['id']==ref['surface'] and kind==K0['type']
    paired=None
    if kind=='CYLINDER':
        a,b=cell(C0['vals']['radius'][0]),cell(K0['vals']['radius'][0])
        ans=compare(a,b)
        assert ans==q['localResult'] and ans in ('closedCellsSeparated','closedCellsTouchButEvenTieRejects')
        radiusBody.add(z['h']);excluded.add(z['h']);count['cylinderCommonRadiusExcluded']+=1
    else:
        C=C0['vals']['centre'];P=K0['vals']['pvec'];N=K0['vals']['normal']
        K=v(K0,'normal')
        fixed=compare(project(C,K),project(P,K))
        assert fixed==q['localResult']
        iv=(F(0),F(0),True,True)
        for x,y,n in zip(C,P,N):
            iv=add_iv(iv,product(difference(cell(x),cell(y)),cell(n)))
        if iv[0]>0 or iv[1]<0:
            ans='closedIntervalExcludes';excluded.add(z['h']);planeBody.add(z['h'])
        elif not check_contains(iv,F(0)):
            ans='excludedAtEvenTie';excluded.add(z['h']);planeBody.add(z['h'])
        elif fixed=='sharedInterior':ans='fixedNormalAlreadyFeasible'
        else:ans='unconstrainedNormalAdmitsZero'
        count['plane_'+ans]+=1;families[fixed][ans]+=1
        nc=C0['vals']['normal']
        W=v(C0,'normal')
        lam=dot(K,W)/sq(W)
        assert K==mul(W,lam) and lam
        bound=(F(0),F(0),True,True)
        for x,y,n,m in zip(C,P,N,nc):
            h=intersect(cell(n),scale_cell(cell(m),lam))
            bound=add_iv(bound,product(difference(cell(x),cell(y)),h))
        assert (iv[0]<=bound[0]<=bound[1]<=iv[1])
        paired='sharedInterior' if bound[0]<0<bound[1] else (
            'sharedIncludedBoundary' if check_contains(bound,F(0)) else 'excludes')
        if ans=='fixedNormalAlreadyFeasible':assert paired=='sharedInterior'
        if ans=='closedIntervalExcludes':assert paired=='excludes'
        count['pairedParallelPlane_'+paired]+=1
        families[fixed]['paired_'+paired]+=1
    out.append(dict(key=k,code=z['code'],frame=z['expanded'],kind=kind,result=ans,parallelNormalRatioModel=paired))
assert not want and not need and len(out)==309
assert not any(k.startswith('plane_') and k.endswith('AlreadyFeasible') for k in families['closedCellsSeparated'])
print(json.dumps(dict(counts=count,transitions=families,
                      bodies=dict(anyExclusion=len(excluded),ringOnlyExclusion=len(excluded&ringBodies),
                                  cylinderExclusion=len(radiusBody),planeExclusion=len(planeBody)),
                      results=out),sort_keys=True,separators=(',',':')))
