from collections import Counter
from fractions import Fraction as Q
import json,lzma,struct,sys
def d(s):
    return tuple(map(Q,struct.unpack('>'+'d'*(len(s)//16),bytes.fromhex(s)))) if s else None
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sign(x):return (x>0)-(x<0)
def inc(car,p):
    if p is None:return 'noOwnedVertex'
    _,k,w,b=car
    if not w:return 'unsupported'
    if any(v is None for v in w.values()):return 'nonfiniteOrNullWord'
    V={n:d(v) for n,v in w.items()}
    R=V.get('radius',(None,))[0]
    x=minus(p,V.get('pvec',V.get('centre')))
    if k=='LINE':
        return 'on' if any(V['direction']) and not any(cross(x,V['direction'])) else 'off'
    A=V.get('normal',V.get('axis'))
    if k=='PLANE':
        return 'on' if any(A) and not dot(x,A) else 'off'
    if dot(A,A)!=1 or dot(V['x_axis'],V['x_axis'])!=1 or dot(A,V['x_axis']):return 'nonUnitFrame'
    z=dot(x,A); r=dot(x,x)-z*z
    if k=='CIRCLE':return 'on' if z==0 and r==R*R else 'off'
    if k=='CYLINDER':return 'on' if r==R*R else 'off'
    if k=='CONE':
        s,=V['sin_half_angle'];c,=V['cos_half_angle']
        if not c:return 'unsupported'
        # Prior reports preserve both axial conventions; no negative unless both fail.
        return 'bothConePredicatesOff' if all(r!=(R+i*z*s/c)**2 for i in (1,-1)) else 'coneConventionAmbiguous'
    if k=='TORUS':
        R,=V['major_radius']; t,=V['minor_radius']
        if not R>t>0:return 'unsupported'
        y=r+z*z+R*R-t*t
        return 'on' if y>=0 and y*y==4*R*R*r else 'off'
    raise AssertionError(k)
A=json.load(sys.stdin)
prior=next(r for r in json.load(open(sys.argv[1])) if r['h'].startswith('3c4752f1'))
assert len(A)==1 and len(A[0]['groups'])==1
g=A[0]['groups'][0]; data=g.pop('gdata')
assert A[0]==prior
P={int(k):d(v) for k,v in data['points'].items()}
old=next(q for q in json.load(lzma.open(sys.argv[2])) if q['h']==prior['h'] and q['body']==2)
assert old['section']==1 and old['body']==g['body']+1 and old['faceCount']==g['faces'] and old['edgeCount']==g['top']['edges']
(a,z,raw),trimSlots=data['identity']
o=old['boundary']['edge']['root']
assert (a,z-a,raw+1)==(o['at'],o['bytes'],o['i'])
for t,p,q in trimSlots:
    scope=next(x for x in old['finsWithAlternative'] if x[0]==602 and x[2]==t+1)
    assert [p,q]==scope[-1]['parameterBits']
rows=[]; F=[]; count=Counter()
for i,points,c,fins in data['edges']:
    pts=[P.get(v) for v in points]
    if not c:
        k='FIN-only'; pred=[]; stored=None
    else:
        k=c[1]; raw=c[2]; src=c[3] if k=='TRIMMED_CURVE' else c
        pred=[inc(src,p) if src else 'unsupported' for p in pts]
        stored=None
        if k=='TRIMMED_CURVE':
            w=[d(raw[f]) for f in ('point_1','point_2')]
            stored=[[(w[i] is not None and p is not None and w[i]==p) for i in (0,1)] for p in pts]
            if src and src[1]=='LINE':
                base,vec=(d(src[2][k]) for k in ('pvec','direction'))
                params=[d(raw[k]) for k in ('parm_1','parm_2')]
                finite=[None if w[i] is None or params[i] is None else w[i]==tuple(x+y*params[i][0] for x,y in zip(base,vec)) for i in (0,1)]
            else:finite=None
            stored=[stored,finite]
        count['carrierBasis',src[1] if src else 'missing',tuple(pred)]+=1
    count['edge',k]+=1
    rows.append([i,points,k,pred,stored,[[q,p,face,c[0] if c else None] for q,p,face,c in fins]])
for i,c,ps in data['faces']:
    r=[inc(c,P.get(v)) for v in ps]
    cnt=Counter(r)
    F.append([i,c[0],c[1],dict(sorted(cnt.items()))])
    count['face',c[1], 'allKnownOn' if r and set(r)=={'on'} else 'strictOff' if ('off'in r or 'bothConePredicatesOff'in r) else 'withoutFullWitness']+=1
assert len(rows)==315 and len(F)==122
print(json.dumps(dict(frame=g['digest'],body=g['body'],earlierIdentity=data['identity'],rows=rows,faces=F,counts=[[str(k),v] for k,v in sorted(count.items())]),separators=(',',':')))
