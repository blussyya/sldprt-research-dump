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

def audit(r,x):
    K=list(map(F,x['knots'])); C=[list(map(F,v)) for v in x['control']]
    U=F(2**1074)
    O,N,*V=[[a/U for a in map(F,y)] for y in [*x['plane'],*x['vertices']]]
    # The row-major controls and physical POINTs use the same source dyadic scale.
    assert all(h[3]==U for h in C)
    C=[[t/U for t in h] for h in C]
    assert all(not dot(sub(v,O),N) for v in V)
    occupied=[]
    for k in range(3,len(C)):
        a,b=K[k:k+2]
        if a==b:continue
        P=bezier(a,b,k,3,K,C)
        for t in (F(0),F(1,4),F(1,2),F(3,4),F(1)):
            B=[comb(3,i)*t**i*(1-t)**(3-i) for i in range(4)]
            assert [dot(B,x) for x in zip(*P)]==[dot(local_cox(K,3,k,a+(b-a)*t),x) for x in zip(*C)]
        R=[dot(sub(p[:3],sc(O,p[3])),N) for p in P]
        assert all(p[3]==1 for p in P)
        f=power(R)
        if occupied:assert occupied[-1][2]==a and occupied[-1][3][-1]==P[0]
        occupied.append((k,a,b,P,f))
    assert len(occupied)==x['priorSpanCount']
    assert sum(not z[-1] for z in occupied)==x['priorCoplanar']
    e=[occupied[0][3][0][:3],occupied[-1][3][-1][:3]]
    if x['sense']<0:e.reverse()
    assert [v==p for v,p in zip(V,e)]==r['rawClampedEndpointMatches']
    zero=[i for i,z in enumerate(occupied) if not z[-1]]
    runs=[]
    for i in zero:
        if not runs or i!=runs[-1][-1]+1:runs.append([i])
        else:runs[-1].append(i)
    events=[]
    for run in runs:
        result=[]
        for i in run:
            k,a,b,P,_=occupied[i]
            result.append([k,*[root_count(P,v) for v in V]])
        for j in (1,2):
            selected=[m[j] for m in result]
            assert not any(a['all'] for a in selected)
            for a,b in zip(selected,selected[1:]):assert a['right']==b['left']
        events.append(result)
    # Refuse any run with no exact parameter root for either of the ordered vertices.
    eligible=sum(all(any(q[j]['left'] or q[j]['right'] or q[j]['inside'] for q in run)
                     for j in (1,2)) for run in events)
    assert not eligible
    return {'edge':r['edge'],'storedEdge':r['storedEdge'],'spanCount':len(occupied),
            'nonidentityDegrees':dict(Counter(len(z[-1])-1 for z in occupied if z[-1])),
            'coplanarRuns':events,'eligibleRuns':eligible,
            'endpointsAreOrderedBasisEnds':r['rawClampedEndpointMatches'],'domainOrder':x['sense']}

# Exact planar test curve (t,t^2,0), represented as a cubic Bernstein polynomial.
fixture=[[F(i,3),F(i*(i-1),6),F(0),F(1)] for i in range(4)]
controls={
 'interior':root_count(fixture,[F(1,2),F(1,4),F(0)]),
 'in_plane_off_curve':root_count(fixture,[F(1,2),F(1,2),F(0)]),
 'left':root_count(fixture,[F(0)]*3),
 'right':root_count(fixture,[F(1),F(1),F(0)]),
 'repeated_root':counts([F(1,4),F(-1),F(1)])
}
assert controls['interior']==controls['repeated_root']=={'all':False,'left':False,'right':False,'inside':1}
assert controls['in_plane_off_curve']=={'all':False,'left':False,'right':False,'inside':0}
assert controls['left']=={'all':False,'left':True,'right':False,'inside':0}
assert controls['right']=={'all':False,'left':False,'right':True,'inside':0}

me=json.load(sys.stdin);old=json.load(open(sys.argv[2])); out=[]
for r in me['profile']:
    x=r.pop('nativeExactInput')
    if x is not None:out.append(audit(r,x))
assert me==old and len(out)==16
assert sum(len(r['coplanarRuns']) for r in out)>0
print(json.dumps({'h':me['h'],'code':me['code'],'config':me['config'],'body':me['body'],
                  'stream':me['stream'],'expanded':me['expanded'],'records':out,'controls':controls},
                 sort_keys=True,separators=(',',':')))
