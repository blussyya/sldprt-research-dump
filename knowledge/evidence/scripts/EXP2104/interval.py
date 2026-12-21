"""Test the literal cylindrical equation over closed saved XYZ cells."""
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json,math,struct,sys

def values(span):
    p,z,raw=span
    b=bytes.fromhex(raw)
    assert len(b)==z-p and len(b)%8==0
    return [(v[0],b[a:a+8]) for a,v in zip(range(0,len(b),8),struct.iter_unpack('>d',b))]

def good(v):
    return all(math.isfinite(x)and abs(x)<sys.float_info.max and raw.hex()!='c2bc928f996e0000' for x,raw in v)

def cell(x,bits):
    if x==0:
        d=Q(1,2**1075)
        return (-d,Q(0))if bits[0]&128 else (Q(0),d)
    c=Q(x)
    return (c+Q(math.nextafter(x,-math.inf)))/2,(c+Q(math.nextafter(x,math.inf)))/2

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return tuple(a[i]*b[j]-a[j]*b[i] for i,j in ((1,2),(2,0),(0,1)))
def scale(x,k):return tuple(sorted((x[0]*k,x[1]*k)))
def sub(x,y):return x[0]-y[1],x[1]-y[0]
def square(x):
    a,b=x
    return (0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b))

def box(p,A,O,r):
    a2=dot(A,A); r2=r*r*a2
    w=tuple(x-y for x,y in zip(p,O))
    cross0=cross(A,w)
    exact=dot(cross0,cross0)-r2
    def value(W):
        k=dot(A,W)
        return a2*dot(W,W)-k*k-r2
    assert exact==value(w)
    return exact,value

def proof(center,cells,A,O,r):
    f0,fn=box(center,A,O,r)
    W=tuple((a-x,b-x)for (a,b),x in zip(cells,O))
    cross_enclosure=[square(sub(scale(W[j],A[i]),scale(W[i],A[j]))) for i,j in ((1,2),(2,0),(0,1))]
    central=tuple(x-y for x,y in zip(center,O))
    a2=dot(A,A);d=dot(A,central); rr=r*r*a2
    lower=f0+sum(scale(u,2*a2*x-2*d*a)[0]
          for u,x,a in zip(((l-v,h-v)for (l,h),v in zip(cells,center)),central,A))
    upper=max(fn(w)for w in product(*W))
    lo,hi=sum(x[0]for x in cross_enclosure)-rr,sum(x[1]for x in cross_enclosure)-rr
    assert lo<=f0<=hi and lower<=f0<=upper and lower<=upper
    assert all(lower<=fn(w)<=upper for w in product(*W))
    return f0,(lo,hi),(lower,upper)

def sign(a):return (a>0)-(a<0)
def excluded(a):return 1 if a[0]>0 else -1 if a[1]<0 else 0
def interpret(p,A,O,r):
    C=tuple(x for x,_ in p)
    f0,v,w=proof(tuple(map(Q,C)),tuple(cell(x,b)for x,b in p),A,O,r)
    ex,ew=excluded(v),excluded(w)
    assert not ex or ex==sign(f0)
    assert not ew or ew==sign(f0)
    return [sign(f0),ex,ew]

def demo(A,p,r):
    return interpret([(v,struct.pack('>d',v))for v in p],tuple(map(Q,A)),(Q(3),Q(4),Q(0)),Q(r))
assert demo((0,0,2),(5.,4.,7.),2)==[0,0,0]
assert demo((0,0,2),(6.,4.,7.),2)==[1,1,1]
assert demo((0,0,2),(4.,4.,7.),2)==[-1,-1,-1]
assert demo((0,0,-4),(6.,4.,7.),2)==[1,1,1]
assert cell(0.0,bytes(8))==(0,Q(1,2**1075))
assert cell(-0.0,bytes.fromhex('8000000000000000'))==(-Q(1,2**1075),0)

frames=json.load(sys.stdin);out=[];counts=Counter();perfile={};joint=Counter();terminal=Counter();overlap=[]
for fr in frames:
    k=fr['h']
    G=perfile.setdefault(k,Counter())
    identity=[fr[x]for x in ('h','code','config','stream','frame','expandedDigest')]
    for c in fr['curves']:
        n=c['count'];data=values(c['xyz'])
        assert len(data)==n*3
        ss=[]
        for s in c['cylinders']:
            v=[values(s[k])for k in ('o','a','x','r')]
            assert [len(t)for t in v]==[3,3,3,1]
            O,A,X,R=[tuple(Q(x)for x,_ in t) if good(t) else None for t in v]
            if O is None or A is None or R is None or not any(A)or R[0]<=0:
                ss.append(None);continue
            if dot(A,A)!=1:role='nonunit axis'
            elif X is None or dot(X,X)!=1 or dot(A,X)!=0:role='unit axis, unproved basis'
            else:role='unit orthogonal frame'
            ss.append((A,O,R[0],role))
        ts=[]
        for index,L in enumerate(c['limits']):
            v=values(L['xyz'])if L and L['xyz'] else []
            r=0 if index==0 else n-1
            xyz=[raw for _,raw in data[r*3:r*3+3]]
            ts.append(None if not L else [L['id'],L['type'],[j for j in range(len(v)//3)if [raw for _,raw in v[j*3:j*3+3]]==xyz]])
        E=c['edge']; fin=[]
        if E:
            for p in E['points']:
                if not p:fin.append(None);continue
                point=[b for x,b in values(p['xyz'])]
                fin.append([p['id'],p['fin'],p['vertex'],p['curveSlot'],
                    [j for j in (0,n-1) if [b for x,b in data[3*j:3*j+3]]==point]])
        terminal['curves']+=1
        terminal['reciprocal edges']+=bool(E)
        terminal['raw LIMIT pointers']+=sum(bool(x)for x in ts)
        terminal['same LIMIT twice']+=bool(ts[0] and ts[1] and ts[0][0]==ts[1][0])
        terminal['LIMIT endpoint tuple copies']+=sum(bool(x and x[2])for x in ts)
        for f in fin:
            terminal['owned POINTs']+=bool(f)
            if f:
                terminal['FIN curve slot | '+f[3][0]]+=1
                terminal['POINT repeats either terminal']+=bool(f[-1])
        results=[]
        for j in range(n):
            pp=data[j*3:j*3+3]
            role='first' if j==0 else 'last' if j==n-1 else 'interior'
            groups=[]
            for k0,s in enumerate(ss):
                residual=any(a<c['fieldStart']+(4*j+2*k0+2)*8 and z>c['fieldStart']+(4*j+2*k0)*8 for a,z in c['residual'])
                if s is None or not good(pp):
                    record=['refused',residual,None]
                else:
                    A,O,r,kind=s
                    v=interpret(pp,A,O,r)
                    if j==0:
                        reverse=interpret(pp,tuple(-2*x for x in A),O,r)
                        assert reverse==v
                    record=[kind,residual,v]
                groups.append(record)
                name,v=record[0],record[2]
                for C in (counts,G):
                    C[name+' | samples']+=1
                    C[name+' | '+role]+=1
                    C[name+' | residual word present']+=residual
                    if v is not None:
                        C[name+' | exact incident']+=v[0]==0
                        C[name+' | cross exclusion']+=bool(v[1])
                        C[name+' | tangent/corner exclusion']+=bool(v[2])
                        C[name+' | either exclusion']+=bool(v[1] or v[2])
                        C[name+' | both overlap']+=not(v[1] or v[2])
                        C[name+' | residual and exclusion']+=residual and bool(v[1] or v[2])
                        C[name+' | terminal excluded']+=role!='interior' and bool(v[1] or v[2])
                assert v is None or v[0]!=0 or v[1]==v[2]==0
            nn=[x for x in groups if x[0]=='nonunit axis']
            ex=lambda x:x[2] is not None and bool(x[2][1] or x[2][2])
            joint['rows']+=1
            joint['rows with nonunit']+=bool(nn)
            joint['rows with at least one nonunit exclusion']+=any(ex(x)for x in nn)
            joint['rows with at least one exclusion']+=any(ex(x)for x in groups)
            joint['rows with both excluded']+=all(ex(x)for x in groups)
            joint['rows with neither excluded']+=not any(ex(x)for x in groups)
            if nn and not any(ex(x)for x in nn):
                overlap.append([identity[:5],c['curve'],j,any(ex(x)for x in groups)])
            results.append(groups)
        out.append([identity,c['curve'],c['chart'],c['data'],[x['id']for x in c['cylinders']],c['xyz'][:2],
                    c['extra'],c['residual'],ts,None if E is None else [E['id'],E['body'],E['fins'],fin],results])
print(json.dumps(dict(counts=dict(counts),byFile=perfile,joint=dict(joint),terminal=dict(terminal),nonunitOverlap=overlap,curves=out),sort_keys=True,separators=(',',':')))
