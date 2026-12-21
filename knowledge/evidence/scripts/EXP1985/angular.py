from fractions import Fraction as Q
from hashlib import sha256
from math import factorial, inf, isfinite, isqrt, nextafter
from pathlib import Path
import json
import struct
import subprocess
import sys

p=Path(sys.argv[1])
here=Path(__file__).parent
assert sys.argv[2:]==['net','1547eec8']
scope=sys.argv[3]
original=json.load(sys.stdin)
assert len(original)==1
a=original[0]
rows=[]
for z in a['presence']:
    angular=z.pop()
    for item in angular:
        rows.append([z[0],z[1],z[3],z[11],z[15],item])
proof=subprocess.check_output([sys.executable,'-B',str(here/'audit.py'),str(p),'net',scope],
                              input=json.dumps(original,separators=(',',':')).encode())
assert sha256(proof).hexdigest()=='5c76240a90f5608ed59da997ac4f7fe4169cb1a9717f75ce282580fa913fc06b'
assert len(rows)==6
ns={}
src=(p/'EXP1715/certify.py').read_text().split('\nclaimed={}')[0]
exec(compile(src,'exact rational angle bounds','exec'),ns)
add,scl,dot,cross,pi,atan2=(ns[k] for k in ('add','scl','dot','cross','pi','atan2'))

def values(s):
    return tuple(Q(x) for x in struct.unpack('>'+'d'*(len(s)//16),bytes.fromhex(s)))
def cell(s):
    v=struct.unpack('>d',bytes.fromhex(s))[0]
    if not(isfinite(v) and abs(v)<float.fromhex('0x1.fffffffffffffp1023')):return None
    return ((Q(nextafter(v,-inf))+Q(v))/2,(Q(nextafter(v,inf))+Q(v))/2)
def state(w,c):
    if c is None:return 'noCell'
    if c[0]<w[0]<=w[1]<c[1]:return 'strict'
    if w[1]<c[0] or w[0]>c[1]:return 'excluded'
    return 'overlap'
def sqrt(x):
    k=1<<272
    v=isqrt(x.numerator*k*k//x.denominator)
    assert v>0 and Q(v,k)**2<=x<Q(v+1,k)**2
    return Q(v,k),Q(v+1,k)
def multiply(a,b):
    q=[x*y for x in a for y in b];return min(q),max(q)
def divide(a,b):
    assert b[0]>0
    return multiply(a,(1/b[1],1/b[0]))
def deg(x):return (x,x)
def diff(a,b):return tuple(x-y for x,y in zip(a,b))
def sc(a,s):return tuple(x*s for x in a)
def plus(a,b):return tuple(x+y for x,y in zip(a,b))

def angle(x,y):
    assert x and (y[0]>0 or y[1]<0)
    t=[atan2(q,x,68) for q in y]
    return min(q[0] for q in t),max(q[1] for q in t)

def compare(Q0,carrier,target,sh):
    n,origin,axis,reference,radius=carrier
    O,D,X=map(values,(origin,axis,reference));R,=values(radius)
    W=diff(Q0,O); A=dot(D,D); XX=dot(X,X); proj=dot(D,X); Y=cross(D,X); yy=dot(Y,Y)
    assert A>0 and XX>0 and yy>0 and R>0
    Xperp=diff(X,sc(D,proj/A))
    y=dot(W,Y); x=dot(W,X)
    xx=dot(W,Xperp)
    invX=dot(W,cross(Y,D))/yy;invY=y/yy
    models=[('raw dot',x,deg(y)),('inverse affine',invX,deg(invY)),
            ('orthogonal direction',xx,divide(deg(y),sqrt(A)))]
    outcomes=[]
    for label,X0,Y0 in models:
        if X0==0 or Y0[0]<=0<=Y0[1]:
            outcomes.append([label,'axis-aligned withheld'])
            continue
        for abscissa,ys,ref in [(X0,Y0,'source'),(-X0,scl(Y0,-1),'reversed reference')]:
            th=angle(abscissa,ys)
            for sense in [1,-1]:
                for turn in [-2,-1,0,1,2]:
                    b=add(scl(th,sense),scl(pi(68),2*turn))
                    status=state(b,cell(target))
                    displaced=[[d,state(b,cell(w))]for d,w in sh]if status!='excluded' else []
                    outcomes.append([label,ref,sense,turn,status,displaced])
    radial=dot(W,W)-dot(W,D)**2/A-R*R
    return outcomes,[A==1,XX==1,proj==0,int(radial>0)-int(radial<0)]

def trig(x,odd):
    assert abs(x)<32
    result=Q(0)
    offset=int(odd)
    for n in range(128):
        k=2*n+offset
        result+=(-1)**n*x**k/factorial(k)
    power=254+offset+1
    error=abs(x)**power/factorial(power)
    return result-error,result+error

def point_checks(P,words,carrier,u,v):
    _,o,d,x,r=carrier
    O,D,X=map(values,(o,d,x)); R,=values(r)
    D2=dot(D,D); XP=diff(X,sc(D,dot(D,X)/D2));Y=cross(D,X)
    c=trig(u,False);s=trig(u,True)
    q=[]
    for model in ['stored affine frame','orthogonal unit directions']:
        if model=='stored affine frame': axes=[list(map(deg,k)) for k in [D,X,Y]]
        else:
            axes=[[divide(deg(w),sqrt(dot(k,k))) for w in k] for k in [D,XP,Y]]
        d,x,y=axes
        xyz=[add(add(deg(o),scl(d0,v)),scl(add(multiply(x0,c),multiply(y0,s)),R))
             for o,d0,x0,y0 in zip(O,d,x,y)]
        q.append([model,[state(w,cell(b)) for w,b in zip(xyz,words)]])
    return q

positive=angle(Q(1),deg(Q(1)))
assert state(positive,cell('3fe921fb54442d18'))=='strict'
assert state(scl(positive,-1),cell('3fe921fb54442d18'))=='excluded'
assert state(angle(Q(-1),deg(Q(-1))),cell('3fe921fb54442d18'))=='excluded'
summary=[]
for data,curve,code,supports,axial,item in rows:
    j,offset,P,ang,travel,carriers,sh=item
    assert code==4 and j==10 and [k[0] for k in carriers]==[t[0] for t in supports]
    assert len([x for x in axial if x[1]==j and x[0]==1 and x[2]==3 and x[3]==1 and all(x[4])])==1
    Q0=values(P); ang0,=values(ang); travel0,=values(travel)
    checks=[compare(Q0,m,ang,sh) for m in carriers]
    points=point_checks(Q0,[P[i:i+16]for i in range(0,len(P),16)],carriers[1],ang0,travel0)
    summary.append([data,curve,j,offset,[(z[1],z[0])for z in checks],points])
hits=[]
for data,curve,j,off,predicates,points in summary:
    first,second=predicates
    assert all(r[4]=='excluded' for r in first[1] if len(r)>=5)
    found=[r for r in second[1] if len(r)>=5 and r[4]!='excluded']
    assert len(found)==3 and all(rr[1]=='source' and rr[2]==1 and rr[4]=='strict' for rr in found)
    assert len(set(rr[3] for rr in found))==1
    assert all(all(v=='excluded' for _,v in rr[5]) and len(rr[5])==4 for rr in found)
    assert points[0][1]==points[1][1]
    hits.append([data,curve,j,off,found[0][3],points[0][1]])
assert sum(all(z=='strict' for z in row[-1]) for row in hits)==1
print(json.dumps({'file':a['h'],'angularWitnesses':hits,'config':a['config'],'code':a['code'],'proofRows':summary,
                  'joinedPresenceProofSHA256':sha256(proof).hexdigest()},separators=(',',':'),sort_keys=True))
