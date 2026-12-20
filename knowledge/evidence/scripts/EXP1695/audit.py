from collections import Counter
from fractions import Fraction as F
import json
import struct
import sys

ANALYTIC={'PLANE','CYLINDER','CONE','SPHERE','TORUS'}


def xyz(v):
    return tuple(map(F,v))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def sgn(x):
    return (x>0)-(x<0)


def point(row):
    return xyz(struct.unpack('>ddd',bytes.fromhex(row)))


def radial_bin(radius,q):
    sign=sgn(q-radius*radius)
    if not sign:
        return None
    def at_least(k):
        edge=radius+sign*F(2)**k
        return edge>=0 and (q>=edge*edge if sign>0 else q<=edge*edge)
    k=-60
    while not at_least(k):k-=1
    while at_least(k+1):k+=1
    assert at_least(k) and not at_least(k+1)
    return [k,k+1]


def support(s):
    v=s['values']
    O,A,X=xyz(v.get('pvec',v.get('centre'))),xyz(v.get('normal',v.get('axis'))),xyz(v['x_axis'])
    if dot(A,A)!=1 or dot(X,X)!=1 or dot(A,X)!=0:
        return None
    k=s['kind']
    r=F(v['radius']) if k in ('CYLINDER','SPHERE','CONE') else None
    if r is not None and (r<0 or not r and k!='CONE'):
        return None
    if k=='CONE':
        if not v['cos_half_angle'] or not v['sin_half_angle']:
            return None
        a=F(v['sin_half_angle'])/F(v['cos_half_angle'])
    elif k=='TORUS':
        R,r=F(v['major_radius']),F(v['minor_radius'])
        if not R>r>0:
            return None
    def check(P):
        d=sub(P,O);z=dot(d,A);q=dot(d,d)-z*z
        if k=='PLANE':return [sgn(z)]
        if k=='CYLINDER':return [sgn(q-r*r)]
        if k=='SPHERE':return [sgn(dot(d,d)-r*r)]
        if k=='CONE':
            x,y=r+a*z,r-a*z
            return [None if x<=0 else sgn(q-x*x),None if y<=0 else sgn(q-y*y)]
        m=q+z*z+R*R-r*r
        return [-1 if m<0 else sgn(m*m-4*R*R*q)]
    def radial(P):
        if k!='CONE':return None
        d=sub(P,O);z=dot(d,A);q=dot(d,d)-z*z
        return [radial_bin(v,q) if v>0 else None for v in (r+a*z,r-a*z)]
    return A,O,check,radial


inp=json.load(sys.stdin)
out=[];pairs=Counter();tot=Counter()
for f in inp['rows']:
    cases=[]
    for c in f['C']:
        ss=c['surfaces'];k=tuple(s['kind'] for s in ss); role=c['edgeRole']; L=c['limits']
        pairs[k+('all',)]+=1
        if not set(k)<=ANALYTIC:
            continue
        pairs[k+('analytic',)]+=1
        if not (role['refers'] and role['finPair'] and role['supportsOwned'] and not role['secondaryFINs']):
            pairs[k+('unbound',)]+=1
            continue
        pairs[k+('bound',)]+=1
        if not L or any(x is None for x in L):
            pairs[k+('missingLimit',)]+=1
            continue
        if [x['type'] for x in L]!=['L','L'] or any(x['n']!=1 for x in L):
            pairs[k+('notSimpleLL',)]+=1
            continue
        pairs[k+('simpleLL',)]+=1
        cand=[support(s) for s in ss]
        if any(a is None for a in cand):
            pairs[k+('nonunitOrUnsupported',)]+=1
            continue
        pairs[k+('testedStrict',)]+=1
        p,q=(point(l['position']['word']) for l in L)
        raw_chart=c['chart']['position']['word']
        edge_sum=(raw_chart[:48],raw_chart[-48:])
        limit_matches=[l['position']['word']==w for l,w in zip(L,edge_sum)]
        p0,p1=[z if z is None else xyz(z['xyz']) for z in role['ends']]
        resid=[[s[2](x) for s in cand] for x in (p,q)]
        forward=[x[0]==0 for a in resid for x in a]
        alternate=[x[-1]==0 for a in resid for x in a]
        forwardOK=all(forward)
        altOK=all(alternate)
        if forwardOK:pairs[k+('allEndpointsForward',)]+=1
        if altOK:pairs[k+('allEndpointsOppositeCones',)]+=1
        if forwardOK and altOK:pairs[k+('allEndpointsBoth',)]+=1
        if p==q:pairs[k+('sameLimitPoint',)]+=1
        bind=(p0 is not None and p1 is not None and (p,q)==(p0,p1),
              p0 is not None and p1 is not None and (p,q)==(p1,p0))
        a,b=[x[0] for x in cand]
        line=k==('PLANE','PLANE') and any(cross(a,b))
        circle=set(k)=={'PLANE','CYLINDER'} and not any(cross(a,b))
        if line:pairs[k+('nonparallelLine',)]+=1
        if circle:pairs[k+('perpendicularCircle',)]+=1
        if (line or circle) and (forwardOK or altOK) and p!=q:pairs[k+('simpleCandidate',)]+=1
        cases.append({'curve':c['index'],'ownerEdge':role['owner'],'body':role['body'],'faces':role['faces'],
           'supportPair':k,'supportIds':[s['index'] for s in ss],'limits':[l['index'] for l in L],
           'bothSourceLimitsSamePoint':p==q,'edgeVertexOrderMatches':bind,'chartBoundaryTripletsEqualLimitBytes':limit_matches,
           'literalSignedSupportResidualsAtEnds':resid,'simpleInfiniteLine':line,'simpleFullCircle':circle,
           'literalConeRadialGapPow2MetresByLimitAndSupport':[[s[3](v) for s in cand] for v in [p,q]],
           'independentEdgeVertexIds':[v['v'] if v else None for v in role['ends']],
           'independentEdgePointIds':[v['p'] if v else None for v in role['ends']],
           'limitVertexExactEqualityMatrix':[[v is not None and l==v for v in [p0,p1]] for l in [p,q]],
           'literalSignedSupportResidualsAtEdgeVertices':[[s[2](v) for s in cand] if v is not None else None for v in [p0,p1]]})
    out.append({**{k:f[k] for k in ['h','i','c','a','end','rf','expanded','width','schema']},'cases':cases})
print(json.dumps({'pairs':[[*k,v] for k,v in sorted(pairs.items())],'frames':out},sort_keys=True,separators=(',',':')))
