from fractions import Fraction as Q
from math import inf, isqrt, nextafter
import struct

def plus(a,b):return a[0]+b[0],a[1]+b[1]
def minus(a,b):return a[0]-b[1],a[1]-b[0]
def times(a,b):
    v=[x*y for x in a for y in b]
    return min(v),max(v)
def square(a):
    lo,hi=sorted(x*x for x in a)
    return (Q(0) if a[0]<=0<=a[1] else lo),hi
def clip(a,b):
    if a is None or b is None:return None
    x,y=max(a[0],b[0]),min(a[1],b[1])
    return (x,y) if x<=y else None
def into(a,b):
    return a is not None and b[0]<a[0]<=a[1]<b[1]
def bounds(q,p=192):
    if not q:return Q(0),Q(0)
    assert q>0
    z=1<<p
    k=isqrt((q.numerator*z*z)//q.denominator)
    a,b=Q(k,z),Q(k+1,z)
    assert a*a<=q<b*b
    return (a,a) if a*a==q else (a,b)
def signed_root(q,side):
    if q[1]<0:return None
    a,b=bounds(max(q[0],0))[0],bounds(max(q[1],0))[1]
    return (a,b) if side>0 else (-b,-a)

def cell(bits):
    val=struct.unpack('>d',bytes.fromhex(bits))[0]
    if val==0:
        lim=Q(1,1<<1075)
        return (-lim,Q(0)) if bits.startswith('8') else (Q(0),lim)
    return (Q(val)+Q(nextafter(val,-inf)))/2,(Q(val)+Q(nextafter(val,inf)))/2

def project(word,O,frame):
    out=[]
    for e in frame:
        j,=([i for i,d in enumerate(e) if d])
        assert e[j] in (-1,1)
        b=minus(cell(word[16*j:16*j+16]),(O[j],O[j]))
        out.append(b if e[j]>0 else (-b[1],-b[0]))
    return out

def solve(orig,R,B,b,K,L,H):
    X,Y,Z=orig
    used=[0,0,0]
    signs=[]
    for iy in (-1,1):
      for iz in (-1,1):
        remains=False
        one=False
        for swapped in (False,True):
            U,W=(Y,X) if swapped else (X,Y)
            q=[(U,0)]
            side=iy
            if swapped:
                side=1 if X[0]>0 else -1 if X[1]<0 else None
                if side is None:
                    continue
                if not clip(U,(0,U[1]) if iy>0 else (U[0],0)):continue
                U=clip(U,(0,U[1]) if iy>0 else (U[0],0))
                assert U is not None
                q=[(U,0)]
            witnesses=0
            while q and witnesses<511:
                V,i=q.pop()
                witnesses+=1
                w=signed_root(minus((R*R,R*R),square(V)),side)
                valid=clip(w,W)
                if valid is None:
                    used[0]+=1
                    continue
                x,y=(valid,V) if swapped else (V,valid)
                r=plus((B,B),times((b,b),plus((K,K),x)))
                if r[1]<=0:
                    used[1]+=1
                    continue
                r=(max(r[0],0),r[1])
                span=signed_root(minus(square(r),square(plus((L,L),y))),iz)
                z=minus(span,(H,H)) if span is not None else None
                if clip(z,Z) is None:
                    used[1]+=1
                    continue
                t=sum(V)/2
                u=signed_root(minus((R*R,R*R),square((t,t))),side)
                if into(u,W) and U[0]<t<U[1]:
                    xf,yf=(u,(t,t)) if swapped else ((t,t),u)
                    sy=1 if yf[0]>0 else -1 if yf[1]<0 else 0
                    rf=plus((B,B),times((b,b),plus((K,K),xf)))
                    if rf[0]>0 and sy==iy:
                        zi=signed_root(minus(square(rf),square(plus((L,L),yf))),iz)
                        H0=minus(zi,(H,H)) if zi is not None else None
                        if into(H0,Z):
                            one=True
                            signs.append([iy,iz])
                            break
                if i>=10:
                    used[2]+=1
                    remains=True
                else:q.extend([((V[0],t),i+1),((t,V[1]),i+1)])
            if q: remains=True
            if one:break
            if not remains and witnesses:break
        if not one and remains:signs.append([iy,iz,'unresolved'])
    state='strict witness' if any(len(v)==2 for v in signs) else 'unresolved' if signs else 'strict exclusion'
    return dict(state=state,branchControls=signs,searchCounts=used)
