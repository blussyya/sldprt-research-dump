"""Certify the selected cylinder/cylinder branch over its angular interval."""
from fractions import Fraction
import json
import math
from pathlib import Path
import struct
import sys

from mpmath import iv

iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 60
f=lambda h:Fraction(struct.unpack('<d',bytes.fromhex(h))[0])
d=lambda h:iv.mpf(f(h).numerator)/f(h).denominator
vec=lambda a:[d(x)for x in a]
dot=lambda a,b:sum(s*t for s,t in zip(a,b))
add=lambda a,b:[s+t for s,t in zip(a,b)]
sub=lambda a,b:[s-t for s,t in zip(a,b)]
mul=lambda a,b:[s*b for s in a]
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
norm=lambda a:iv.sqrt(sum(q**2 for q in a))
unit=lambda a:mul(a,1/norm(a))
F=lambda x:iv.mpf(x.numerator)/x.denominator
sgn=lambda q:1 if q>0 else -1 if q<0 else 0
up=lambda a:math.ceil(math.nextafter(float(a.b)*1e21,math.inf))
down=lambda a:math.floor(math.nextafter(float(a.a)*1e21,-math.inf))
ANG=iv.mpf('1e-12')
TAU=2*iv.pi


def analyze(row,i):
    if row.get('refused'):return {'status':row['refused']}
    S=row['supports'];C,Q=(vec(S[k]['p'])for k in (i,1-i))
    A,B=(unit(vec(S[k]['a']))for k in (i,1-i))
    r,R=(d(S[k]['radius'])for k in (i,1-i))
    if not any(cross(*([f(x)for x in k['a']]for k in S))):
        return {'status':'parallel axes'}
    ortho=lambda z,V:sub(z,mul(V,dot(z,V)))
    J=unit(cross(A,B))
    w=ortho(A,B)
    W=norm(w)
    n=unit(w)
    rawSeed=row['start'][1] if row.get('start') else None
    closed=row['vertices'] is None
    if closed:
        if row['types']!=['H','H'] or rawSeed is None or row['end'][1]!=rawSeed:
            return {'status':'no reliable closed seed'}
        P=[vec(rawSeed),vec(rawSeed)]
    elif all(row['vertices']):
        P=[vec(p)for p,t in row['vertices']]
    else:return {'status':'incomplete vertices'}
    orient=(-1)**sum(s['sense']=='-'for s in S)*(1 if row['edgeSense']else -1)
    def theta_grad(P):
        X=unit(ortho(sub(P,C),A))
        g=[X,unit(ortho(sub(P,Q),B))]
        if i==1:g.reverse()
        return dot(cross(*g),cross(A,X))*orient
    if not closed:
        sa,sb=(theta_grad(p)for p in P)
        reverse=float(abs(sb).b)>float(abs(sa).b)
        if reverse:P.reverse();orient=-orient
    else:reverse=False
    direction=sgn(theta_grad(P[0]))
    if not direction:return {'status':'azimuth orientation unresolved'}
    X=unit(ortho(sub(P[0],C),A))
    Y=cross(A,X)
    E=unit(ortho(sub(P[1],C),A))
    angle=TAU*direction if closed or P[0]==P[1] else iv.atan2(dot(E,Y),dot(E,X))
    if not sgn(angle):return {'status':'degenerate azimuth span'}
    if sgn(angle)==-direction:angle+=TAU*direction
    signs=[sgn(dot(sub(p,Q),n))for p in P if abs(dot(sub(p,Q),n))>iv.mpf('1e-12')]
    if not signs or len(set(signs))!=1:return {'status':'root sign differs at the two vertices'}
    side=signs[0]

    def cc(theta):
        v=add(C,mul(add(mul(X,iv.cos(theta)),mul(Y,iv.sin(theta))),r))
        q=sub(v,Q)
        y=dot(q,J)
        return R**2-y**2,v,q

    if closed:
        rad=R**2-(abs(dot(sub(C,Q),J))+r)**2
        if not rad>0:return {'status':'closed interval not certified'}
        boxes,bound=1,down(rad)
    else:
        boxes=0
        bound=math.inf
        trials=0
        todo=[(Fraction(0),Fraction(1),0)]
        while todo:
            trials+=1
            if trials>4096:return {'status':'interval budget exhausted'}
            a,b,dep=todo.pop()
            u=iv.mpf([F(a),F(b)])*angle
            rad,*_=cc(u)
            if rad>0:
                boxes+=1;bound=min(bound,down(rad));continue
            if rad<0 or dep==43:return {'status':'radicand cannot be bounded positive'}
            m=(a+b)/2
            todo.extend(((a,m,dep+1),(m,b,dep+1)))
    def point(theta,side):
        root,p,q=cc(theta)
        if not root>0:return None
        z=(-dot(q,n)+side*iv.sqrt(root))/W
        return add(p,mul(A,z))
    E=[point(t,side)for t in (iv.mpf(0),angle)]
    if None in E:return {'status':'endpoint root cannot be bounded'}
    gaps=[up(norm(sub(p,q)))for p,q in zip(P,E)]
    if reverse:gaps.reverse()
    # LIMITs compare the wider saved curve and can be outside the finite EDGE.
    ltests=[]
    for rowLimit in (row.get('start'),row.get('end')):
        if not rowLimit or not rowLimit[1]:continue
        p=vec(rowLimit[1])
        u=unit(ortho(sub(p,C),A))
        theta=iv.atan2(dot(u,Y),dot(u,X))
        q=point(theta,side)
        ltests.append(up(norm(sub(p,q)))if q is not None else None)
    lscore=max(ltests)if len(ltests)==2 and None not in ltests else None
    tests=[]
    opposite=[]
    wrong_only=0
    for raw in row['chart'][1:-1]:
        p=vec(raw)
        u=unit(ortho(sub(p,C),A))
        theta=iv.atan2(dot(u,Y),dot(u,X))
        if sgn(theta)==-direction:theta+=TAU*direction
        if not (abs(theta)>ANG and abs(theta)<abs(angle)-ANG and sgn(theta)==direction):continue
        q,z=point(theta,side),point(theta,-side)
        if q is None or z is None:continue
        a0,a1=up(norm(sub(p,q))),up(norm(sub(p,z)))
        tests.append(a0)
        opposite.append(down(norm(sub(p,z))))
        wrong_only+=a0>10**12 and a1<=10**12
    return {'status':'certified','seed':'closed H/H'if closed else 'native vertices',
            'reverse':reverse,'side':side,'startSupport':i,'boxes':boxes,'radicandLowerSquareMetres':float(bound)/1e21,
            'endpointUpperZeptometres':gaps,'chartCompared':len(tests),'chartInteriorAll':max(0,len(row['chart'])-2),
            'chartUpperZeptometres':max(tests)if tests else None,'wrongRootLowerZeptometres':min(opposite)if opposite else None,
            'oppositeOnlyChartWithin1nm':wrong_only,'limitUpperZeptometres':lscore}


for line in Path(sys.argv[1]).open():
    r=json.loads(line)
    c=[analyze(r,i)for i in (0,1)]
    viable=[x for x in c if x['status']=='certified']
    def priority(x):
        close=max(x['endpointUpperZeptometres'])<=10**12
        l=x['limitUpperZeptometres']
        return (not close, l is None or l>10**12, max(x['endpointUpperZeptometres']))
    out=min(viable,key=priority)if viable else {'status':'not certified'}
    out['twoLimitUpperZeptometres']=[x.get('limitUpperZeptometres')for x in c]
    out['controls']=[x['status']for x in c]
    out['twoChartUpperZeptometres']=[x.get('chartUpperZeptometres')for x in c]
    if viable and max(out['endpointUpperZeptometres'])>10**12:
        out['status']='vertex discrepancy at 1 nm'
    elif viable and (out['chartUpperZeptometres']or 0)>10**12:
        out['status']='chart discrepancy at 1 nm'
    if r.get('bodyResLinear'):
        out['sourceBodyResolutionLowerZeptometres']=down(d(r['bodyResLinear']))
    print(json.dumps({**{k:r[k]for k in ('h','edge','curve','group','code','types')},**out},separators=(',',':')))
