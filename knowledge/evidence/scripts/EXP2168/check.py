from collections import Counter,defaultdict
from itertools import combinations, product as sign_product
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
p=S/'EXP2164/check.py'
base=p.read_text()
s0=base.index('want={tuple(z[\'key\'])')
s1=base.index('def difference(')
lead=base[:s0]+base[s1:base.index('for z in json.load(sys.stdin):')]
exec(compile(lead,str(p),'exec'),globals())
paired=json.load(lzma.open(S/'EXP2164/proof.json.xz'))
ceilProof={tuple(r['key']):r for r in paired['results'] if r['kind']=='PLANE'}
def read(words):return [F(struct.unpack('>d',bytes.fromhex(w))[0]) for w in words]
scope=set(json.load(lzma.open(S/'EXP2160/proof.json.xz'))['sameStrictUseRingOnlyBodies'])

def normalize(cons):
    out={}
    for a,b,strict in cons:
        k=next((abs(v0)for v0 in a if v0),None)
        if k is None:
            if b<0 or (strict and not b):return None
            continue
        a=tuple(v0/k for v0 in a);b/=k
        q=out.get(a)
        if q is None or b<q[0] or (b==q[0] and strict and not q[1]):
            out[a]=(b,strict)
    return [(a,b,k)for a,(b,k)in out.items()]

def feasible(rows):
    work=normalize(rows)
    if work is None:return False
    for left in (2,1,0):
        z=[];plus=[];minus=[]
        for (a,b,s) in work:
            t=a[left];rest=a[:left]
            if not t:z.append((rest,b,s))
            elif t>0:plus.append((t,rest,b,s))
            else:minus.append((t,rest,b,s))
        for p,A,B,f in plus:
            for n,C,D,g in minus:
                z.append((tuple((-n)*x+p*y for x,y in zip(A,C)),(-n)*B+p*D,f or g))
        work=normalize(z)
        if work is None:return False
    return True

def unit(i):
    return tuple(F(i==j) for j in range(3))
def options(iv):
    o=[]
    if iv[0]<0:o.append(-1)
    if check_contains(iv,F(0)):o.append(0)
    if iv[1]>0:o.append(1)
    return o
def plus_bounds(words,signs):
    L=[];H=[];left=right=True
    for w,s in zip(words,signs):
        a,b,k,l=cell(w)
        if s<0:a,b,k,l=b,a,l,k
        elif not s:a=b=F(0);k=l=True
        L.append(a);H.append(b);left=left and k;right=right and l
    return L,H,left,right

def whole_direction(normals,positions):
    p=normals[0]
    box=[cell(w)for w in p]
    P=read(p)
    for N in normals[1:]:
        n=read(N)
        lam=dot(P,n)/sq(n)
        assert lam and P==mul(n,lam)
        box=[intersect(x,scale_cell(cell(w),lam))for x,w in zip(box,N)]
    for i in range(3):assert check_contains(box[i],P[i])
    for signset in sign_product(*(options(a)for a in box)):
        eq=[]
        for j,(v0,t) in enumerate(zip(box,signset)):
            lo,hi,l0,h0=v0
            Hj=unit(j);Lj=tuple(-k for k in Hj)
            eq.extend(((Hj,hi,not h0),(Lj,-lo,not l0)))
            if t>=0:eq.append((Lj,F(0),t>0))
            if t<=0:eq.append((Hj,F(0),t<0))
        pp=[plus_bounds(w,signset)for w in positions]
        for (A,_,a,_) in pp:
            for (_,B,_,b) in pp:
                eq.append((tuple(sub(A,B)),F(0),not(a and b)))
        if feasible(eq):return True
    return False

def self_check():
    x,y,z=map(unit,(0,1,2))
    O=F(0)
    neg=lambda v:tuple(-r for r in v)
    assert feasible([(x,O,False),(neg(x),O,False)])
    assert not feasible([(x,O,True),(neg(x),O,False)])
    assert feasible([(x,F(2),True),(neg(x),F(-1),True),(z,F(1),False)])
    assert not feasible([(x,F(1),False),(y,F(1),False),(tuple(neg(add(x,y))),F(-2),True)])
    assert feasible([(x,F(1),False),(y,F(1),False),(tuple(neg(add(x,y))),F(-2),False)])
self_check()
C=Counter();out=[]
for z in json.load(sys.stdin):
    rings=defaultdict(dict)
    for r in z['rims']:
        a=r['source'];X=v(a,'x_axis');N=v(a,'normal')
        for u in r['uses']:
            S0=u['surface']
            if S0['type']!='PLANE':continue
            K=v(S0,'normal')
            if not sq(N) or not sq(K) or any(cross(K,N)) or dot(K,X) or dot(K,cross(N,X)):
                continue
            group=rings[S0['id']]
            assert r['edge'] not in group or group[r['edge']][1:3]==(a,S0)
            group[r['edge']]=(u,a,S0)
    for k,r in sorted(rings.items()):
        rr=list(r.items())
        if len(rr)<2:continue
        plane=rr[0][1][2];normal=plane['vals']['normal'];P=read(normal);origin=plane['vals']['pvec']
        assert all(row[2]==plane for _,row in rr)
        normals=[normal]+[row[1]['vals']['normal']for _,row in rr]
        positions=[origin]+[row[1]['vals']['centre']for _,row in rr]
        C['sharedPlaneGroups']+=1;C['qualifiedRingUses']+=len(rr)
        ivs=[project(o,P)for o in positions]
        individual=[compare(ivs[0],a)for a in ivs[1:]]
        intersectFixed=all(compare(a,b) in ('sharedInterior','sharedAttainableBoundary')
                           for a in ivs for b in ivs)
        C['fixedNormalSharedFeasible']+=intersectFixed
        individuallyParallel=[]
        for j in range(1,len(normals)):
            fixed=individual[j-1] in ('sharedInterior','sharedAttainableBoundary')
            u=fixed or whole_direction([normals[0],normals[j]],[positions[0],positions[j]])
            individuallyParallel.append(u)
            edge,row=rr[j-1];fin=row[0]
            q=ceilProof.get((z['h'],edge,fin['fin'],fin['face']))
            if q:
                assert u==(q['parallelNormalRatioModel']!='excludes')
        groupFeasible=intersectFixed or (all(individuallyParallel) and whole_direction(normals,positions))
        assert groupFeasible or not intersectFixed
        C['parallelNormalsSharedFeasible']+=groupFeasible
        introduced=not groupFeasible and all(individuallyParallel)
        relaxed=groupFeasible or whole_direction(normals[:1],positions)
        assert relaxed or not groupFeasible
        C['freePlaneNormalSharedFeasible']+=relaxed
        C['jointOnlyExclusions']+=introduced
        C['jointOnlyExcludesEvenFreePlaneNormal']+=introduced and not relaxed
        pairExclusions=[]
        if introduced:
            ids=[e for e,_ in rr]
            for (i,X),(j,Y) in combinations(zip(ids,positions[1:]),2):
                iv=(F(0),F(0),True,True)
                for a,b,n in zip(X,Y,normal):
                    iv=add_iv(iv,product(difference(cell(a),cell(b)),cell(n)))
                if iv[0]>0 or iv[1]<0:
                    pairExclusions.append([i,j])
            C['jointOnlyWithLooserPairExclusion']+=bool(pairExclusions)
        C['literalGroupsWithAnyNonzeroOffset']+=not all(dot(sub(read(o),read(origin)),P)==0 for o in positions)
        out.append(dict(source=z['h'],code=z['code'],config=z['config'],frame=z['expanded'],plane=k,
                        edges=[e for e,_ in rr],fin=[a[0]['fin'] for _,a in rr],
                        fixedNormalCompatible=intersectFixed,parallelNormalsCompatible=groupFeasible,
                        individuallyParallelCompatible=individuallyParallel,additionalGroupExclusion=introduced,
                        separateUnconstrainedNormalPairExclusions=pairExclusions,freePlaneNormalCompatible=relaxed))
print(json.dumps(dict(counts=C,results=out),sort_keys=True,separators=(',',':')))
