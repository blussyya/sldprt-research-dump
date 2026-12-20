"""Find exact endpoint parameters inside a stored B_CURVE basis."""
import json
import lzma
import sys
from collections import Counter

prev_base = sys.argv[1:3]
s = open(prev_base[1]).read().split('with xopen(sys.argv[2]')[0]
sys.argv = [sys.argv[0], prev_base[0], *sys.argv[3:]]
exec(compile(s, prev_base[1], 'exec'))

def value(P, x):
    v = F(0)
    for c in reversed(P):
        v = v*x+c
    return v

def substitute(P, origin, scale):
    return [scale**j * sum(comb(i,j)*v*origin**(i-j) for i,v in enumerate(P) if i>=j)
            for j in range(len(P))]

def irrational_control_prime(P):
    from math import gcd, lcm
    denom = lcm(*(c.denominator for c in P))
    A = [int(c*denom) for c in P]
    unit = gcd(*A)
    A = [c//unit for c in A]
    for p in (2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97,101,103,107,109,113,127):
        if A[-1] % p and all(sum(a*pow(k,j,p)for j,a in enumerate(A))%p for k in range(p)):
            return p
    return None

assert irrational_control_prime(list(map(F, (-1,0,2)))) == 3
assert irrational_control_prime(list(map(F, (2,0,-8)))) is None

def isolate(P):
    assert closed_root_counts(P)==(False, False, 1)
    a,b=F(0),F(1)
    for _ in range(96):
        m=(a+b)/2
        if not value(P,m):
            return m,m
        l=closed_root_counts(substitute(P,a,m-a))
        assert l in ((False,False,0),(False,False,1))
        if l[2]:
            b=m
        else:
            a=m
    assert closed_root_counts(substitute(P,a,b-a))==(False,False,1)
    return a,b

assert isolate(list(map(F, (-1,2))))==(F(1,2),F(1,2))
asym=isolate(list(map(F, (-1,0,2))))
assert asym[0]**2 < F(1,2) < asym[1]**2
assert asym[1]-asym[0]==F(1,2**96)

def parameter_roots(span, target, K):
    known = set()
    unknown = []
    multiple = 0
    for index, (P, (a,b)) in enumerate(zip(span, K)):
        w = [q[3] for q in P]
        xyz = [bezier_power(sub([q[i] for q in P], sc(w,z))) for i,z in enumerate(target)]
        D = gcd(gcd(xyz[0], xyz[1]), xyz[2])
        n = closed_root_counts(D)
        if n is None:
            multiple += 1
            continue
        s,t,c = n
        if s: known.add(a)
        if t: known.add(b)
        if c:
            R = D[:]
            while not R[0]:
                R = R[1:]
            while not sum(R):
                R = divide_by_u_minus_1(R)
            if len(R) == 2:
                root = -R[0]/R[-1]
                assert c == 1 and 0 < root < 1 and not value(D, root)
                known.add(a+(b-a)*root)
            else:
                unknown.append((index,c,R))
    return (sorted(known),unknown,multiple)

def audit(p,q):
    r = {k: q[k] for k in ('h','group','code','config','edge','basis','inputDigest','degree','rational','spanCount','decodedEdgeSense')}
    r['exactWholePlane'] = any(x.get('exact') and x['type']=='PLANE' for x in q['finiteIdentitySupports'])
    assert p['topology']=='two distinct vertices' and p['params'] is None
    c = p['c']
    if c['periodic'] or c['closed']:
        return {**r,'result':'nonopen basis'}
    assert hashlib.sha256(json.dumps([c['degree'],c['dim'],c['rat'],c['xyz'],c['knots'],c['mult'],None],
                     separators=(',',':')).encode()).hexdigest() == q['inputDigest']
    span = intervals(p)
    k = [F(u) for u,m in zip(c['knots'],c['mult']) for _ in range(m)]
    d,n = c['degree'],c['nc']
    keys = [(k[j],k[j+1]) for j in range(d,n) if k[j]<k[j+1]]
    V = list(map(vr,p['vr']))
    assert len(span)==len(keys)==q['spanCount']
    assert all(t[3]>0 for P in span for t in P)
    assert all(project(a[-1])==project(b[0]) for a,b in zip(span,span[1:]))
    if V[0]==V[1]:
        return {**r,'result':'coincident distinct vertex positions'}
    closed = [parameter_roots(span,v,keys) for v in V]
    r['endpointRationalCounts'] = [len(ks) for ks,rs,z in closed]
    r['endpointHigherDegreeCounts'] = [sum(j for _,j,_ in rs) for ks,rs,z in closed]
    r['constantPieces'] = [z for ks,rs,z in closed]
    if any(z for ks,rs,z in closed):
        return {**r,'result':'constant endpoint span refused'}
    if any(not ks and not rs for ks,rs,z in closed):
        return {**r,'result':'at least one endpoint absent exactly'}
    if any(len(ks)+sum(j for _,j,_ in rs)!=1 for ks,rs,z in closed):
        return {**r,'result':'nonunique parameter refused'}
    if any(rs for ks,rs,z in closed):
        bounds=[]
        for ks,rs,z in closed:
            if ks:
                bounds.append((ks[0],ks[0],None))
            else:
                index,n,R=rs[0]
                assert n==1
                a,b=keys[index]
                x,y=isolate(R)
                proof=dict(span=index,normalizedRootBracket=[name(x),name(y)],
                           degree=len(R)-1,noRationalRootPrime=irrational_control_prime(R),polynomialSHA256=hashlib.sha256(json.dumps(list(map(name,R)),separators=(',',':')).encode()).hexdigest())
                bounds.append((a+(b-a)*x,a+(b-a)*y,proof))
        r['higherDegreeEndpointCertificates']=[q for x,y,q in bounds]
        r['uBounds']=[[name(x),name(y)]for x,y,_ in bounds]
        r['uDomain']=[name(keys[0][0]),name(keys[-1][-1])]
        if not (bounds[0][1]<bounds[1][0] if p['sense'] else bounds[1][1]<bounds[0][0]):
            return {**r,'result':'unique root order unresolved'}
        if all(x==y for x,y,_ in bounds):
            a,b=[x for x,y,_ in bounds]
        else:
            return {**r,'result':'unique proper subcut with isolated root','exactOccupiedSupport':[]}
    else:
        a,b = [ks[0] for ks,rs,z in closed]
    if not (a<b if p['sense'] else b<a):
        return {**r,'result':'exact endpoint order mismatch'}
    r['endpointAtOwnOuterKnot'] = [a==keys[0][0],b==keys[-1][-1]] if p['sense'] else [a==keys[-1][-1],b==keys[0][0]]
    if all(r['endpointAtOwnOuterKnot']):
        return {**r,'result':'unique full basis cut'}
    lo,hi=sorted((a,b))
    cr=[P for P,(x,y) in zip(span,keys)if max(x,lo)<min(y,hi)]
    assert cr
    rs = {key: (name(v), any(v==x or v==y for x,y in keys))
          for key,v in zip(('start','end'),(a,b))}
    # A whole-piece support proof also covers that piece's subinterval.
    # Analytic polynomial identities cannot hold on a proper subinterval only.
    exact=[f['type'] for f in p['fs']if f['signature'] is not None and all(support(P,f) is True for P in cr)]
    return {**r,'result':'unique proper subcut','rationalParameters':rs,'exactOccupiedSupport':exact}

with lzma.open(sys.argv[2], 'rt') as f:
    proof=json.load(f)
prior={(q['h'],q['edge']):q for q in proof if q.get('interval')=='whole basis domain only' and q['topology']=='two distinct vertices'}
out=[]
counts={}
for p in json.load(sys.stdin):
    q=prior.pop((p['h'],p['edge']),None)
    if q is not None:
        out.append(audit(p,q))
assert not prior
for g in ('original','net'):
    rows=[r for r in out if r['group']==g]
    rates=Counter(r['result'] for r in rows)
    rates['exactPlaneFullCut']=sum(r['result']=='unique full basis cut' and r['exactWholePlane'] for r in rows)
    rates['exactPlaneProperSubcut']=sum('PLANE' in r.get('exactOccupiedSupport',[]) for r in rows)
    rates['properSubcutParts']=len({r['h'] for r in rows if r['result'].startswith('unique proper subcut')})
    counts[g]=rates
print(json.dumps({'summary':counts,'rows':out},sort_keys=True,separators=(',',':')))
