from collections import Counter
from fractions import Fraction as F
from math import nextafter,inf,isfinite,isqrt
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
def hypotheses(P,z,control):
    v=z['values'];kind=z['kind']
    if kind not in ('CONE','CYLINDER','PLANE'):return 'unsupported',[]
    O,A,X=[tuple(map(F,v[k])) for k in ('pvec','normal' if kind=='PLANE' else 'axis','x_axis')]
    ax=dot(A,X)
    Y=cross(A,X)
    aa,xx,yy=dot(A,A),dot(X,X),dot(Y,Y)
    if not aa or not xx or not yy or yy!=aa*xx-ax*ax:return 'singular',[]
    if ax==0:return 'exactly orthogonal',[]
    Xp=tuple(x-a*ax/aa for x,a in zip(X,A))
    pp=dot(Xp,Xp)
    assert pp==yy/aa and not dot(A,Xp) and not dot(Y,Xp)
    D=tuple(p-o for p,o in zip(P,O))
    x,y,h,p=[dot(D,k) for k in (X,Y,A,Xp)]
    out=[]
    def emit(role,z,den,name):
        for sign in (1,-1):
            q=z*sign
            u=(q,q) if den==1 else None
            if u is None:
                S=1<<252;n=isqrt(den.numerator*S*S//den.denominator)
                lo,hi=F(n,S),F(n+1,S)
                assert lo>0 and lo*lo<=den<hi*hi
                u=tuple(sorted((q/lo,q/hi)))
            out.append((role,sign,0,u,name,q,den))
    def linear(role,z,nn,label):
        emit(role,z,1,label+' dot')
        emit(role,z/nn,1,label+' affine')
        emit(role,z,nn,label+' unitProjection')
    if kind=='PLANE':
        linear(0,x,xx,'raw X');linear(0,p,pp,'projected X');linear(1,y,yy,'cross')
    else:
        linear(1,h,aa,'axis')
        if y and x and p:
            for name,t in [('rawAngle',iv.atan2(ivq(y),ivq(x))),
                           ('rawUnitAngle',iv.atan2(ivq(y)/iv.sqrt(ivq(yy)),ivq(x)/iv.sqrt(ivq(xx)))),
                           ('projectedAngle',iv.atan2(ivq(y),ivq(p))),
                           ('projectedUnitAngle',iv.atan2(ivq(y)/iv.sqrt(ivq(aa)),ivq(p)))]:
                for sign in (1,-1):
                    for turn in (-2,-1,0,1,2):
                        r=sign*t+2*turn*iv.pi
                        q=tuple(F(*to_rational(p)) for p in r._mpi_)
                        out.append((0,sign,turn,q,name,None,None))
    return 'admitted',out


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
    payload=raw(d['values']); vals=nums(payload); xyz=nums(raw(p['position']))
    for row in range(n):
        P=tuple(map(F,xyz[3*row:3*row+3]))
        observed=vals[4*row:4*row+4]
        allh={slot:hypotheses(P,x['surfaces'][slot],cause=='peer') for slot in slots}
        for slot,(status,hyp) in allh.items():
            kind=peers[slot][1]
            if kind not in ('PLANE','CONE','CYLINDER'):continue
            for role in (0,1):
                opts=[z for z in hyp if z[0]==role]
                base=cause+' '+kind+' '+str(role)+' '
                C[base+(status if opts or status!='admitted' else 'axis-aligned angular')]+=1
                for r,sign,t,q,formula,num,den in opts:
                    for col,v in enumerate(observed):
                        label='ordered' if col==2*slot+role else 'wrong'
                        if v==0 or v==-3.14158e13 or not isfinite(v):
                            C[base+label+' zero/null/nonfinite']+=1
                            continue
                        w=cell(v)
                        tag=('exact' if num is not None and F(v)**2*den==num*num and ((F(v)>0)==(num>0)) else 'strict') if inside(q,w) else 'overlap' if overlaps(q,w) else 'excluded'
                        C[base+formula+' '+label+' '+tag]+=1
                        if tag!='excluded':
                            at=32*row+8*col
                            shifts=[at+o for o in (-4,-2,2,4) if 0<=at+o<=len(payload)-8]
                            endian=nums(payload[at:at+8][::-1])[0]
                            counts=[overlaps(q,cell(unpack_from('>d',payload,j)[0])) for j in shifts]
                            C[base+' displaced control comparisons']+=len(counts)
                            C[base+' displaced control overlaps']+=sum(counts)
                            C[base+' endian control comparisons']+=1
                            C[base+' endian control overlaps']+=overlaps(q,cell(endian))
                            out.append([h,i,j,c,row,slot,role,col,sign,t,formula,tag,kind])
print(json.dumps({'counts':C,'nonExcluded':out},separators=(',',':'),sort_keys=True))
