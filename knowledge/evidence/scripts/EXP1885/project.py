from collections import Counter
from fractions import Fraction as F
from math import nextafter,inf,isfinite
from hashlib import sha256
from pathlib import Path
from struct import unpack,unpack_from
import json,sys
from mpmath import iv
from mpmath.libmp import to_rational

iv.dps=50
p=Path(sys.argv[2]);s=p.read_text(); exec(compile(s[:s.index('claimed={}')],str(p),'exec'))
def ivq(v):return iv.mpf(v.numerator)/v.denominator
def nums(data):return unpack('>'+str(len(data)//8)+'d',data)
def raw(p):
    r=bytes.fromhex(p['word'])
    assert len(r)==p['end']-p['at']
    return r
def cell(w):
    a,b=nextafter(w,-inf),nextafter(w,inf)
    if not (isfinite(w) and isfinite(a) and isfinite(b)):return None
    return (F(a)+F(w))/2,(F(w)+F(b))/2
def overlaps(a,c):
    return c is not None and a[0]<=c[1] and c[0]<=a[1]
def inside(a,c):
    return c is not None and c[0]<a[0]<=a[1]<c[1]
def polar(y,x):
    if not y or not x:return None
    return iv.atan2(y,x)
def hypotheses(P,z):
    v=z['values'];kind=z['kind']
    if kind not in ('CONE','CYLINDER','TORUS','PLANE'):return []
    O,A,X=[tuple(map(F,v[k])) for k in ('centre' if kind=='TORUS' else 'pvec','normal' if kind=='PLANE' else 'axis','x_axis')]
    Y=cross(A,X)
    if dot(A,A)!=1:return []
    transverse=dot(A,X)==0 and dot(X,X)>0 and dot(X,X)==dot(Y,Y)
    if kind in ('PLANE','TORUS') and not transverse:return []
    D=tuple(p-o for p,o in zip(P,O))
    x,y,h=[dot(D,k) for k in (X,Y,A)]
    out=[]
    def angle(role,theta):
        if theta is None:return
        for sign in (1,-1):
            for turn in (-2,-1,0,1,2):
                t=sign*theta+2*turn*iv.pi
                out.append((role,sign,turn,tuple(F(*to_rational(v)) for v in t._mpi_)))
    if kind=='PLANE':
        if dot(X,X)!=1:return []
        return [(role,sign,0,(q*sign,q*sign)) for role,q in enumerate((x,y)) for sign in (1,-1)]
    if transverse:angle(0,polar(ivq(y) if y else None,ivq(x) if x else None))
    if kind=='TORUS':
        R,r=F(v['major_radius']),F(v['minor_radius'])
        if dot(X,X)!=1:return [] and R>r>0
        rr=x*x+y*y
        if rr and rr!=R*R and h:angle(1,iv.atan2(ivq(h),iv.sqrt(ivq(rr))-ivq(R)))
    else:out.extend((1,sign,0,(sign*h,sign*h)) for sign in (1,-1))
    return out

frames={(f['h'][:8],f['stream'],f['frame']):f for f in json.load(sys.stdin)}
C=Counter();out=[]
for h,i,j,c,z,g,peers,a,b,n,sd,ed,slots,cause in json.load(open(sys.argv[1]))['targets']:
    f=frames[h,i,j]
    assert (f['streamDigest'],f['expandedDigest'])==(sd,ed)
    x=next(r for r in f['C'] if r['index']==c)
    d=next(r for r in f['data'] if r['index']==g)
    p=x['chart'];assert p['index']==z and p['parsedXYZMatches'] and p['n']==p['chartCount']==n
    assert dict(f['charts'])[z]==[['INTERSECTION',c,'chart']]
    assert d['refs']==[['INTERSECTION',c,'intersection_data']] and d['type']==4
    assert [[s['index'],s['kind']] for s in x['surfaces']]==peers
    assert (a,b)==(d['values']['at'],d['values']['end']) and b-a==32*n
    vals=nums(raw(d['values'])); xyz=nums(raw(p['position']))
    for row in range(n):
        P=tuple(map(F,xyz[3*row:3*row+3]))
        observed=vals[4*row:4*row+4]
        allh={slot:hypotheses(P,x['surfaces'][slot]) for slot in slots}
        for slot,hyp in allh.items():
            kind=peers[slot][1]
            if kind not in ('PLANE','CONE','CYLINDER'):continue
            for role in (0,1):
                opts=[(r,sign,t,q) for r,sign,t,q in hyp if r==role]
                base=cause+' '+kind+' '+str(role)+' '
                C[base+('guarded' if opts else 'not admitted')]+=1
                for r,sign,t,q in opts:
                    for col,v in enumerate(observed):
                        label='ordered' if col==2*slot+role else 'wrong'
                        if v==0 or v==-3.14158e13 or not isfinite(v):
                            C[base+label+' zero/null/nonfinite']+=1
                            continue
                        w=cell(v)
                        tag='strict' if inside(q,w) else 'overlap' if overlaps(q,w) else 'excluded'
                        C[base+label+' '+tag]+=1
                        if tag!='excluded':out.append([h,i,j,c,row,slot,role,col,sign,t,tag])
print(json.dumps({'counts':C,'nonExcluded':out},separators=(',',':'),sort_keys=True))
