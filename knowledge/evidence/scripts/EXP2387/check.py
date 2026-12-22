from collections import Counter
from fractions import Fraction as F
from math import comb
from pathlib import Path
import json,sys

p=Path(sys.argv[1])
exec(compile(p.read_text().split('P=json.load(sys.stdin)')[0],str(p),'exec'))

def noempty(p):
    while p and not p[-1]:p.pop()
    return p

def val(p,t):
    x=F(0)
    for y in p[::-1]:x=x*t+y
    return x

def div(p,q):
    p=list(p)
    out=[F(0)]*max(0,len(p)-len(q)+1)
    while len(p)>=len(q):
        j=len(p)-len(q);a=p[-1]/q[-1]
        out[j]=a
        for i,x in enumerate(q):p[j+i]-=a*x
        noempty(p)
    return noempty(out),p

def gcd(a,b):
    while b:a,b=b,div(a,b)[1]
    return [v/a[-1] for v in a] if a else []

def power(P):
    d=len(P)-1
    return noempty([comb(d,i)*sum((-1)**(i-j)*comb(i,j)*P[j] for j in range(i+1))
                    for i in range(d+1)])

def positive(v):return (v>0)-(v<0)

def counts(p):
    if not p:return {'all':True,'left':True,'right':True,'inside':None}
    l,r=not val(p,0),not val(p,1)
    for a,b,hit in ((0,[-F(0),F(1)],l),(1,[-F(1),F(1)],r)):
        if hit:
            while len(p)>1 and not val(p,a):
                p,rem=div(p,b)
                assert not rem
    d=[v*i for i,v in enumerate(p) if i]
    p=div(p,gcd(p,d))[0] if d else p
    d=[v*i for i,v in enumerate(p) if i]
    poly=[p,d] if d else [p]
    while len(poly)>1:
        v=[-x for x in div(*poly[-2:])[1]]
        if not v:break
        poly.append(v)
    def changes(t):
        signs=[positive(val(v,t)) for v in poly if val(v,t)]
        return sum(a!=b for a,b in zip(signs,signs[1:]))
    k=changes(0)-changes(1)
    assert 0<=k<=3
    return {'all':False,'left':l,'right':r,'inside':k}

def coeffs_to_fin(P,V):
    return [power([row[j]-V[j]*row[3] for row in P]) for j in range(3)]

def root_count(P,V):
    c=coeffs_to_fin(P,V)
    g=[]
    for p in c:g=gcd(g,p)
    return counts(g)

def local_cox(K,p,k,u):
    v=[F(i==k) for i in range(len(K)-1)]
    for d in range(1,p+1):
        v=[((u-K[i])*v[i]/(K[i+d]-K[i]) if K[i+d]>K[i] else F(0))+
           ((K[i+d+1]-u)*v[i+1]/(K[i+d+1]-K[i+1]) if K[i+d+1]>K[i+1] else F(0))
           for i in range(len(v)-1)]
    assert all(x>=0 for x in v) and sum(v)==1
    return v

def root_candidates(P,V,a,b,k):
    pos=[[h[i]/h[3] for h in P] for i in range(3)]
    if any(not min(x)<=v<=max(x) for x,v in zip(pos,V)):
        return set(),[]
    g=[]
    for f in coeffs_to_fin(P,V):g=gcd(g,f)
    c=counts(g)
    exact=set()
    if c['left']:exact.add(a)
    if c['right']:exact.add(b)
    unresolved=[]
    if c['all']:unresolved.append([k,'entire constant cell'])
    elif c['inside']:
        if len(g)==2:
            t=-g[0]/g[1]
            assert 0<t<1 and c['inside']==1
            exact.add(a+(b-a)*t)
        else:
            unresolved.append([k,'nonlinear exact root',c['inside']])
    return exact,unresolved

def audit(r,x):
    U=F(2**1074)
    K=list(map(F,x['knots']))
    C=[[F(t)/U for t in h] for h in x['control']]
    O,N,*V=[[F(t)/U for t in y] for y in [*x['plane'],*x['vertices']]]
    assert all(h[3]==1 for h in C) and r['profileTests'][0]['constantAxialTranslation']
    assert r['priorBasisEndpointMatches']==r['rawClampedEndpointMatches']
    d=[dot(sub(v,O),N) for v in V]
    assert [positive(z) for z in d]==[o['sign'] for o in r['exactSavedPlanePoints']]
    a0=[F(t)/U for t in x['sweepDirection']]
    assert dot(a0,a0)==1
    cc=sub(C[-1][:3],C[0][:3]);cp=sub(cc,sc(a0,dot(cc,a0)))
    assert dot(cp,cp)>0
    psg=[]
    occupied=[]
    for k in range(3,len(C)):
        a,b=K[k:k+2]
        if a==b:continue
        P=bezier(a,b,k,3,K,C)
        for z in (F(0),F(1,4),F(1,2),F(3,4),F(1)):
            B=[comb(3,i)*z**i*(1-z)**(3-i) for i in range(4)]
            y=a+(b-a)*z
            B2=local_cox(K,3,k,y)
            assert [dot(B,x) for x in zip(*P)]==[dot(B2,x) for x in zip(*C)]
        assert all(dot(sub(p[:3],sc(O,p[3])),N)==0 for p in P)
        dv=[positive(dot(sub(q[:3],p[:3]),cp)) for p,q in zip(P,P[1:])]
        assert dv==[1,1,1]
        psg.append(dv)
        if occupied:assert occupied[-1][2]==a and occupied[-1][3][-1]==P[0]
        occupied.append((k,a,b,P))
    assert len(occupied)==x['priorSpanCount']==x['priorCoplanar']
    t0,t1=occupied[0][1],occupied[-1][2]
    if any(d):return {'cells':len(occupied),'status':'unchanged FIN point off peer plane'}
    root=[]
    for v in V:
        exact=set()
        unresolved=[]
        covered=[]
        for k,a,b,P in occupied:
            hit,other=root_candidates(P,v,a,b,k)
            if hit:covered.append(k)
            exact.update(hit);unresolved.extend(other)
        ordered=sorted(exact)
        enums=['basis start' if t==t0 else 'basis end' if t==t1 else 'proper interior' for t in ordered]
        root.append((ordered,{'rationalRootCount':len(ordered),'locations':enums,
                               'rootCells':covered,'unresolved':unresolved}))
    witness={'cells':len(occupied),'canonicalParameterInterval':[str(t0/U),str(t1/U)],'orderedVertexRoots':[v[1] for v in root],
             'independentProjectedBernsteinDerivativeSigns':psg}
    if not all(len(t)==1 and not w['unresolved'] for t,w in root):
        return {**witness,'status':'unresolved endpoint roots' if any(w['unresolved'] for _,w in root)
                else 'no complete actual endpoint pair' if any(not t for t,_ in root) else 'nonunique endpoint parameter'}
    (a,),(b,)=[u for u,_ in root]
    if a==b or positive(b-a)!=x['sense']:return {**witness,'status':'wrong finite parameter order'}
    lo,hi=sorted([a,b])
    count=sum(max(u,lo)<min(v,hi) for _,u,v,_ in occupied)
    assert count>0
    interval=[str(a/U),str(b/U)]
    import hashlib
    return {**witness,'status':'common finite support cut',
            'properInterior':lo>t0 or hi<t1,'cutCellCount':count,
            'parameterHash':hashlib.sha256(json.dumps(interval,separators=(',',':')).encode()).hexdigest()}

def controls():
    test=[[F(i,3),F(i*(i-1),6),F(0),F(1)] for i in range(4)]
    a,b,k=F(7),F(11),3
    known,un=root_candidates(test,[F(1,2),F(1,4),F(0)],a,b,k)
    assert known=={F(9)} and not un
    known,un=root_candidates(test,[F(1,2),F(1,2),F(0)],a,b,k)
    assert not known and not un
    assert root_candidates(test,[F(0)]*3,a,b,k)==({F(7)},[])
    return {'properInteriorRoot':True,'inPlaneOffCurve':True,'boundaryRoot':True}

me=json.load(sys.stdin)
for r in me['profile']:
    x=r.pop('nativeExactInput')
    r['finiteAudit']=audit(r,x)
    if r['finiteAudit']['status']=='common finite support cut':
        r['finiteAudit']['primaryOnlyOnBothSides']=r['finAuxiliaryCurve']==[0,0]
patches=[r.pop('finitePatch') for r in me['profile']]
assert patches[0]==patches[1] and all(r['finiteAudit']['status']=='common finite support cut' for r in me['profile'])
patch=patches[0]
me['literalSweepParameterIntervalMetres']=['0',str(F(int(patch.pop('temporaryAxialDotInteger')),2**2148))]
assert patch['projectedDerivativeStrictPositive'] and patch['loopWindingInSectionAndPositiveTranslationChart']==1
assert all(x['bothActualLineEndpointsOnOneLiteralPeerEndGenerator'] for x in patch['guideProof'])
me['finiteFacePatch']=dict(patch,face=me['profile'][0]['sweptFace'],support=me['profile'][0]['swept'],scope='one native swept face, not whole body')
loops=[r.pop('adjoiningFaceLoops') for r in me['profile']]
assert loops[0]==loops[1]
me['finiteFaceLoop']=loops[0]
z=json.loads((p.parent.parent/'EXP1988/proof.json').read_bytes())
assert z['h']!=me['h'] and sum(r['finiteAudit']['status']=='common finite support cut' for r in z['profile'])==41
me['priorMethodHeldout']=dict(experiment='EXP1988',file=z['h'],frame=z['expanded'],finiteCutCount=41,
                               thisFaceEvidenceIndependent=True)

me['controls']=controls()
print(json.dumps(me,sort_keys=True,separators=(',',':')))
