from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
import struct
import sys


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
                    'residualCoefficientSigns':signs})
    return {'state':'checked','models':out}


total=Counter();types=Counter();gates=Counter();frames=[]
for f in json.load(sys.stdin):
    total.update(f['data']['counts'])
    rows=[]
    for r in f['data']['rows']:
        total['two analytic supports with reciprocal vertexless one-FIN loops']+=1
        types[tuple(s['kind'] for s in r['supports'])]+=1
        v=r['fields']
        O,A,X=map(lambda k:vec(v,k),('centre','normal','x_axis'))
        R=scalar(v,'radius')
        b={k:r[k] for k in ('edge','edgeId','circle','circleId','body','bodyKind','circleSense')}
        b['circleFieldOffsets']={k:[v['at'],v['end']] for k,v in v.items()}
        b['scopeDigest']=hashes([r['fields'],[s['fields'] for s in r['supports']]])
        C=[r['fields'][q]['words'] for q in ['centre','normal','x_axis','radius']]
        S=sorted([[s['kind'],[s['fields'][q]['words'] for q in sorted(s['fields'])]] for s in r['supports']])
        b['sameWordSupportPairDigest']=hashes([C,S])
        if R<=0 or not valid(A,X):
            b['status']='circle frame or radius unassigned'
            gates[b['status']]+=1
            rows.append(b)
            continue
        proofs=[]
        for s in r['supports']:
            ss={k:v for k,v in s.items() if k!='fields'}
            ss['fieldOffsets']={k:[v['at'],v['end']] for k,v in s['fields'].items()}
            N=vec(s['fields'],'normal' if s['kind']=='PLANE' else 'axis')
            ss['rawAxisParallelToCircleNormal']=not any(cross(A,N))
            ss['normalDotSign']=(vp(A,N)>0)-(vp(A,N)<0)
            ss.update(support(s,O,A,X,R))
            assert all(k in ('+','-') for k in s['sense']+[r['circleSense']])
            proofs.append(ss)
        b['supports']=proofs
        strict=all(s['state']=='checked' and all(m['exactEntireLocus'] for m in s['models']) for s in proofs)
        if strict:
            b['status']='exact entire CIRCLE on both supports'
        elif any(s['state']!='checked' for s in proofs):
            b['status']='support frame or angle unassigned'
        elif all(any(m['exactEntireLocus'] for m in s['models']) for s in proofs):
            b['status']='cone sign dependent'
        elif any(all(m['positiveModelDomain'] and not m['exactEntireLocus'] for m in s['models']) for s in proofs):
            b['status']='at least one exact entire-circle inclusion failure'
        else:
            b['status']='unsupported branch or radius'
        gates[b['status']]+=1
        rows.append(b)
    if rows:
        frames.append({**{k:f[k] for k in ('h','code','config','stream','frame','offsets','bytes','streamDigest','expandedDigest')},'rows':rows})
print(json.dumps({'sourceCounts':total,'guardedResults':gates,'orderedSupportPairs':[[*k,n] for k,n in sorted(types.items())],
                  'frames':frames},separators=(',',':'),sort_keys=True))
