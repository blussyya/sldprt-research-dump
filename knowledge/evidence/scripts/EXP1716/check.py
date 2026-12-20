from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
import struct
import sys
from itertools import product
from sympy import Poly, Symbol, gcd


def vals(x):
    return tuple(F(struct.unpack('>d',bytes.fromhex(t))[0]) for t in x['words'])


def vec(x,k):
    a=vals(x[k]);assert len(a)==3
    return a


def scalar(x,k):
    t,=vals(x[k]);return t


def vp(x,y):
    return sum(a*b for a,b in zip(x,y))


def cross(x,y):
    return tuple(x[i-2]*y[i-1]-x[i-1]*y[i-2] for i in range(3))


def pad(p,n):
    return tuple(p)+(F(0),)*(n-len(p))


def add(p,q):
    n=max(len(p),len(q))
    return tuple(x+y for x,y in zip(pad(p,n),pad(q,n)))


def scale(p,s):
    return tuple(x*s for x in p)


def sub(p,q):
    return add(p,scale(q,-1))


def mul(p,q):
    return tuple(sum(p[i]*q[k-i] for i in range(max(0,k-len(q)+1),min(len(p)-1,k)+1))
                 for k in range(len(p)+len(q)-1))


def poly_sq(p):
    return mul(p,p)


def length2(X):
    a=(F(0),)
    for x in X:a=add(a,poly_sq(x))
    return a


def project(X,A):
    z=(F(0),)
    for x,a in zip(X,A):z=add(z,scale(x,a))
    return z


def valid(a,x):
    return vp(a,a)==vp(x,x)==1 and vp(a,x)==0


def hashes(x):
    return sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()


def support(row,O,A,X,r):
    k=row['kind'];v=row['fields'];N=vec(v,'normal' if k=='PLANE' else 'axis');W=vec(v,'x_axis')
    if not valid(N,W):
        return {'state':'literal support frame not orthonormal'}
    Q=vec(v,'centre' if k in ('SPHERE','TORUS') else 'pvec')
    Y=cross(A,X)
    H=(F(1),F(0),F(1))
    U=[(a-b+r*x,2*r*y,a-b-r*x) for a,b,x,y in zip(O,Q,X,Y)]
    Z=project(U,N);Q2=length2(U);Z2=poly_sq(Z);H2=poly_sq(H)
    R2=sub(Q2,Z2)
    p=[]
    if k=='PLANE':
        p=[('plane',Z,True)]
    elif k=='CYLINDER':
        R=scalar(v,'radius')
        p=[('cylinder',sub(R2,scale(H2,R*R)),R>0)]
    elif k=='SPHERE':
        R=scalar(v,'radius')
        p=[('sphere',sub(Q2,scale(H2,R*R)),R>0)]
    elif k=='TORUS':
        R,r0=scalar(v,'major_radius'),scalar(v,'minor_radius')
        central=add(Q2,scale(H2,R*R-r0*r0))
        p=[('ring torus',sub(poly_sq(central),scale(mul(R2,H2),4*R*R)),R>r0>0)]
    else:
        R,ss,cc=[scalar(v,x) for x in ('radius','sin_half_angle','cos_half_angle')]
        if not cc or not ss:
            return {'state':'unverified cone angle words'}
        for label,sg in [('cone positive stored axis',1),('cone opposite stored axis',-1)]:
            s=sg*ss/cc
            axial_offset=R+s*vp(tuple(x-y for x,y in zip(O,Q)),N)
            amp2=(s*r)**2*(vp(X,N)**2+vp(Y,N)**2)
            p.append((label,sub(R2,poly_sq(add(scale(H,R),scale(Z,s)))),axial_offset>0 and axial_offset*axial_offset>amp2))
    out=[]
    for model,poly,domain in p:
        signs=[(x>0)-(x<0) for x in poly]
        out.append({'model':model,'positiveModelDomain':domain,
                    'exactEntireLocus':domain and not any(signs),
                    'residualCoefficientSigns':signs, 'polynomial':poly})
    return {'state':'checked','models':out}



t = Symbol('t')
H = Poly(1+t*t,t,domain='QQ')
degree = {'plane':2,'cylinder':4,'sphere':4,'ring torus':8,
          'cone positive stored axis':4,'cone opposite stored axis':4}


def reduced(model):
    p = model['polynomial']
    n = degree[model['model']]
    assert len(p) == n+1
    top = p[n]
    q = Poly.from_list(p[::-1],t,domain='QQ')
    removed = 0
    while not q.is_zero and q.rem(H).is_zero:
        removed += 1
        q = q.exquo(H)
    assert removed <= n//2
    if not q.is_zero:
        assert (int(q.degree()) < n-2*removed) == (top == 0)
    return q, top, removed


def root_count(q):
    return None if q.is_zero else int(q.sqf_part().count_roots())


assert root_count(Poly((t*t-1)**2,t,domain='QQ')) == 2
assert root_count(H) == 0

prior = json.load(open(sys.argv[1]))
checks = {}
for f in prior['frames']:
    for r in f['rows']:
        if r['status'] == 'at least one exact entire-circle inclusion failure':
            key = (f['h'],f['stream'],f['frame'],f['expandedDigest'],r['edge'])
            assert key not in checks
            checks[key] = r
assert len(checks) == 45
rows = []
counts = Counter()
for f in json.load(sys.stdin):
    for r in f['data']['rows']:
        key = (f['h'],f['stream'],f['frame'],f['expandedDigest'],r['edge'])
        if key not in checks:
            continue
        old = checks.pop(key)
        assert hashes([r['fields'],[s['fields'] for s in r['supports']]]) == old['scopeDigest']
        v = r['fields']
        O,A,X = map(lambda k:vec(v,k),('centre','normal','x_axis'))
        R = scalar(v,'radius')
        assert R>0 and valid(A,X)
        hits = []
        per_support = []
        for s,prev in zip(r['supports'],old['supports'],strict=True):
            now = support(s,O,A,X,R)
            assert now['state'] == prev['state'] == 'checked'
            flipped = support(s,O,A,tuple(-x for x in X),R)
            models = []
            supports = []
            for m,expected,rotation in zip(now['models'],prev['models'],flipped['models'],strict=True):
                assert {k:v for k,v in m.items() if k!='polynomial'} == expected
                q,top,removed = reduced(m)
                assert top == rotation['polynomial'][0]
                fingerprint = hashes([[str(x.p),str(x.q)] for x in q.all_coeffs()])
                models.append({
                    'law':m['model'], 'positiveThroughout':m['positiveModelDomain'],
                    'identity':bool(q.is_zero),
                    'reducedDegree':None if q.is_zero else int(q.degree()),
                    'removedPositiveHFactors':removed,
                    'exactReducedCoefficientDigest':fingerprint,
                    'finiteNecessaryRealRoots':root_count(q),
                    'omittedPointNecessaryRoot':bool(top==0),
                })
                supports.append((m,q,top))
            per_support.append(models)
            hits.append(supports)
        combinations = []
        for pair in product(*hits):
            (a,p,pt),(b,q,qt) = pair
            common = gcd(p,q)
            assert not common.is_zero
            assert (a['positiveModelDomain'] and not p.is_zero) or (b['positiveModelDomain'] and not q.is_zero)
            n, inf = root_count(common),int(pt==0 and qt==0)
            counts['law combinations'] += 1
            counts[f'{n+inf} simultaneous necessary points'] += 1
            combinations.append({'laws':[a['model'],b['model']],
                                 'finiteCommonNecessaryRoots':n,
                                 'omittedPointIsCommonNecessaryRoot':bool(inf)})
        rows.append({'key':key,'scopeDigest':old['scopeDigest'],'supports':per_support,'pairs':combinations})
assert not checks
print(json.dumps({'controls':{'doublePolynomialRootsCountedOnce':True,'positiveHHasNoRealRoot':True,'omittedPointMatchesRotatedConstant':True},
                  'summary':counts,'rows':rows},sort_keys=True,separators=(',',':')))
