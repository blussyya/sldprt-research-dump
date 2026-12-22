from fractions import Fraction as F
from functools import cache
from math import comb,inf,isfinite,nextafter
import json,struct,sys
from collections import Counter

C=json.load(open(sys.argv[1]))
ref={tuple(x[:4]):x[4] for x in C['scopes'] if x[-2]=='refused'}
def get(span):
    raw=bytes.fromhex(span[2]);assert len(raw)==span[1]-span[0] and not len(raw)%8
    return raw
def floats(raw):
    return tuple(x[0] for x in struct.iter_unpack('>d',raw))
def words(span):
    v=floats(get(span));assert all(isfinite(x) and x!=-3.14158e13 for x in v)
    return tuple(map(F,v))
def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))
@cache
def box(v,sign):
    if v==0:
        tiny=F(nextafter(0,inf))/2
        return (-tiny,F(0)) if sign else (F(0),tiny)
    return tuple((F(z)+F(v))/2 for z in (nextafter(v,-inf),nextafter(v,inf)))
def bins(raw):
    v=floats(raw)
    if not all(isfinite(x) and x!=-3.14158e13 for x in v):
        return
    return tuple(map(F,v)),tuple(box(x,bool(raw[i*8]&128)) for i,x in enumerate(v))
def mix(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b,strict=True))
def split(P,t):
    a,b=[],[]
    while P:
        a.append(P[0]); b.append(P[-1])
        P=tuple(mix(x,y,t) for x,y in zip(P,P[1:]))
    return tuple(a),tuple(reversed(b))
def restrict(P,a,b):
    if a==b:
        v=split(P,a)[0][-1]
        return (v,)*len(P)
    assert 0<=a<b<=1
    return split(split(P,b)[0],a/b)[1]
def contract(A,u,v):
    rows=tuple(restrict(P,*v) for P in A)
    return tuple(zip(*(restrict(P,*u) for P in zip(*rows))))
def domain(ax, mode):
    ret=[]
    for a in ax:
        k=words(a['knots']); d=a['degree']; n=a['n']
        assert len(k)==2 and k[0]<k[1] and a['nKnots']==2 and n==d+1 and a['mult']==[n,n]
        P,E=words(a['original']),words(a['extended'])
        assert len(P)==len(E)==2 and not a['periodic']
        if mode=='common':
            ret.append((k,(max(k[0],P[0],E[0]),min(k[1],P[1],E[1]))))
        else:
            ret.append((k,(max(k[0],E[0]),min(k[1],E[1]))))
    return ret
def normalized(D,A):
    if not all(a<=p<=q<=b for (_, (a,b)),(p,q) in zip(D,A,strict=True)):
        return
    return tuple(((p-l)/(r-l),(q-l)/(r-l)) for ((l,r),_),(p,q) in zip(D,A,strict=True))
def plane_coeff(p,O,N):
    return dot(N,tuple(p[i]-O[i]*p[-1] for i in range(3)))
def strict_sign(rows):
    return 1 if all(x>0 for x in rows) else (-1 if all(x<0 for x in rows) else 0)
def xyz_box_misses(P,O,N):
    lo,hi=map(sum,zip(*(sorted((l*n,h*n)) for (l,h),n in zip(P,N,strict=True))))
    z=dot(O,N)
    return z<lo or z>hi
def xyz_status(P,B):
    xyz=tuple(tuple(a[i]/a[-1] for a in P) for i in range(3))
    if all(l<min(q)<=max(q)<h for q,(l,h) in zip(xyz,B,strict=True)):
        return 'strictXYZCell'
    if any(max(q)<l or min(q)>h for q,(l,h) in zip(xyz,B,strict=True)):
        return 'outsideXYZCell'
    return 'undecidedXYZCell'
def curve_controls(A,center,j,interval):
    if j==1:
        A=tuple(zip(*A))
    return restrict(tuple(restrict(r,center,center)[0] for r in A),*interval)
def bernstein(t,d):
    return tuple(comb(d,i)*(1-t)**(d-i)*t**i for i in range(d+1))
def axis_root(A,norm,center,P,O,N,j):
    v=norm[j]
    if v[0]==v[1]:
        return 'pointDomain',None
    line=curve_controls(A,center[1-j],j,v)
    c=tuple(plane_coeff(p,O,N) for p in line)
    if not strict_sign([y-x for x,y in zip(c,c[1:])]):
        return 'notStrictMonotone',None
    if c[0]*c[-1]>0:
        return 'sameSignEnds',None
    if c[0]==0 or c[-1]==0:
        return 'exactCellEnd',xyz_status([line[0 if c[0]==0 else -1]],P)
    lo,hi=F(0),F(1)
    sy=c[-1]>0
    for _ in range(24):
        m=(lo+hi)/2
        point=restrict(line,m,m)[0]
        z=plane_coeff(point,O,N)
        if not z:
            return 'exactBracketMidpoint',xyz_status([point],P)
        if (z>0)==sy:
            hi=m
        else:
            lo=m
    return 'strictRootBracket',xyz_status(restrict(line,lo,hi),P)

def candidate(a,D,xyz,A,O,N):
    if a is None:
        return False
    center,rect=a
    norm=normalized(D,rect)
    t=normalized(D,[(x,x) for x in center])
    if norm is None or t is None or xyz_box_misses(xyz,O,N):
        return False
    nt=tuple(v[0] for v in t)
    return any(axis_root(A,norm,nt,xyz,O,N,j)[1]=='strictXYZCell' for j in (0,1))

counts=Counter()
rows=[]; positives=[]
for f in json.load(sys.stdin):
    key=tuple(f[k] for k in ('h','stream','frame'))
    for r in f.get('rows',[]):
        k=(*key,r['curve'])
        if k not in ref:
            continue
        assert ref.pop(k)==r['nurbs'] and r['rat'] and r['dim']==4
        O,N=map(words,r['plane']);assert any(N)
        controls=words(r['controls']);assert len(controls)==4*3*4
        A=tuple(tuple(tuple(controls[o+i:o+i+4]) for i in range(0,12,4)) for o in range(0,len(controls),12))
        assert all(p[-1]>0 for a in A for p in a)
        X,H=map(get,(r['xyz'],r['data']))
        assert len(X)==24*r['count'] and len(H)==32*r['count']
        domains={m:domain(r['axes'],m) for m in ('common','extended')}
        for i in range(r['count']):
            counts['rows']+=1
            b=H[32*i+16:32*i+32]; rawx=X[i*24:i*24+24]; uv=bins(b); xyz=bins(rawx)
            if uv is None or xyz is None:
                counts['null/nonfinite']+=1
                continue
            center,rect=uv
            px,pxbox=xyz
            which=next((m for m,d in domains.items() if normalized(d,rect)),None)
            endEchoes=[node for node,t,p in r['limits'] if t=='L' and get(p)==rawx]
            if which is None:
                counts['boxOutside']+=1
                continue
            norm=normalized(domains[which],rect)
            nt=tuple(x[0] for x in normalized(domains[which],[(t,t) for t in center]))
            bz=contract(A,*norm)
            assert all(p[-1]>0 for q in bz for p in q)
            pcol=tuple(p for a in bz for p in a)
            sign=strict_sign([plane_coeff(p,O,N) for p in pcol])
            xyzOwn=xyz_box_misses(pxbox,O,N)
            target=xyz_status(pcol,pxbox)
            source=curve_controls(A,nt[1],0,(nt[0],nt[0]))[0]
            sourceCross=curve_controls(A,nt[0],1,(nt[1],nt[1]))[0]
            U,V=(bernstein(nt[0],3),bernstein(nt[1],2))
            explicit=tuple(sum(p[i]*u*v for a,u in zip(A,U,strict=True) for p,v in zip(a,V,strict=True)) for i in range(4))
            assert source==sourceCross==explicit
            originOn=plane_coeff(source,O,N)==0
            equal=tuple(x/source[-1] for x in source[:3])==px
            roots=[axis_root(A,norm,nt,pxbox,O,N,j) for j in range(2)] if not sign and not xyzOwn else []
            counts[which]+=1
            counts['UVBoxPlaneExcluded' if sign else 'UVBoxPlaneUnresolved']+=1
            counts['XYZBoxPlaneExcluded' if xyzOwn else 'XYZBoxPlaneUnresolved']+=1
            counts[target]+=1
            counts['excludedByAny']+=bool(sign or xyzOwn or target=='outsideXYZCell')
            counts['exactPointOnPlane']+=originOn
            counts['exactPointToXYZ']+=equal
            counts['L-LIMITEchoes']+=len(endEchoes)
            for ii,(rt,match) in enumerate(roots):
                counts[f'axis{ii}:{rt}:{match}']+=1
            if any(hit=='strictXYZCell' for _,hit in roots):
                blob=32*i+16
                shifted=[]
                for d in (-8,-4,-2,2,4,8):
                    sid=blob+d
                    if 0<=sid<=len(H)-16:
                        shifted.append(candidate(bins(H[sid:sid+16]),domains[which],pxbox,A,O,N))
                swapped=candidate((center[::-1],rect[::-1]),domains[which],pxbox,A,O,N)
                other=candidate(bins(H[blob-16:blob]),domains[which],pxbox,A,O,N)
                peers=[]
                for ii in (i-1,i+1):
                    if 0<=ii<r['count']:
                        x=bins(X[24*ii:24*ii+24])
                        if x is not None:
                            peers.append(candidate(uv,domains[which],x[1],A,O,N))
                positives.append([*k,i,r['data'][0]+blob,shifted,swapped,other,peers,endEchoes])
            rows.append([*k,i,r['data'][0]+32*i+16,which,sign,xyzOwn,target,originOn,equal,roots,endEchoes])
assert not ref
print(json.dumps(dict(counts=counts,rows=sorted(rows),positives=sorted(positives)),sort_keys=True,separators=(',',':')))
