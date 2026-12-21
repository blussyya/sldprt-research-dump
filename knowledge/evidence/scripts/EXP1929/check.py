from collections import Counter
from fractions import Fraction as Q
from math import isfinite,isqrt,nextafter,inf
from pathlib import Path
import json,struct,sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=60
p=Path(sys.argv[1]);s=(p/'EXP1715/certify.py').read_text().split('\nclaimed={}')[0]
fns={};exec(compile(s,'EXP1715 rational angles','exec'),fns)
dot,cross=fns['dot'],fns['cross']
def words(s):
    b=bytes.fromhex(s)
    assert len(b)%8==0
    return [b[j:j+8]for j in range(0,len(b),8)]
def exact(s):return tuple(Q(struct.unpack('>d',b)[0])for b in words(s))
null=bytes.fromhex('c2bc928f996e0000')
def cell(raw):
    if raw==null:return None
    w=struct.unpack('>d',raw)[0]
    if not isfinite(w) or w==0:return None
    a,b=nextafter(w,-inf),nextafter(w,inf)
    if not(isfinite(a) and isfinite(b)):return None
    return (Q(a)+Q(w))/2,(Q(b)+Q(w))/2
def ivq(x):return iv.mpf(x.numerator)/x.denominator
def box(x):return tuple(Q(*to_rational(v))for v in x._mpi_)
def in_cell(q,c):
    return c and c[0]<q[0]<=q[1]<c[1]
def overlap(q,c):
    return c and c[0]<=q[1] and q[0]<=c[1]
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scl(v,a):return tuple(a*x for x in v)
def absbox(q):
    if q[0]<=0<=q[1]:return Q(0),max(abs(q[0]),abs(q[1]))
    t=tuple(map(abs,q));return min(t),max(t)
def sqrtbin(v):
    S=1<<256; a=isqrt(v.numerator*S*S//v.denominator)
    r=Q(a,S),Q(a+1,S)
    assert 0<r[0] and r[0]**2<=v<r[1]**2
    return r

def model(P,m,mode,cs):
    O,A,X=map(exact,(m['pvec'],m['axis'],m['x_axis']));Y=cross(A,X)
    W=sub(P,O)
    aa=dot(A,A);yy=dot(Y,Y);xx=dot(X,X);ax=dot(A,X)
    assert aa and yy and xx
    cs[mode+' orthogonal samples']+=ax==0
    cs[mode+' nonunit samples']+=aa!=1
    xr,yr=dot(W,X),dot(W,Y)
    ap=dot(W,A)
    v=dot(X,cross(Y,W))/yy
    assert yy==dot(X,cross(Y,A))
    yield 'axialDot',(ap,ap),1,0,(ap,ap)
    yield 'axialAffine',(v,v),1,0,(v,v)
    lo,hi=sqrtbin(aa)
    qq=tuple(sorted((ap/lo,ap/hi)))
    yield 'axialDistance',qq,1,0,qq
    alpha=dot(W,cross(Y,A))/yy;beta=yr/yy
    xp=dot(W,sub(X,scl(A,ax/aa)))
    for kind,x,y,physical in [('angleRawDot',xr,yr,False),('angleAffine',alpha,beta,False),('angleOrthogonal',xp,yr,True)]:
        if not x or not y:
            cs[mode+' '+kind+' axis-aligned refused']+=1;continue
        theta=iv.atan2(ivq(y)/(iv.sqrt(ivq(aa))if physical else 1),ivq(x))
        for sign in (1,-1):
            for turn in (-2,-1,0,1,2):
                yield kind,box(sign*theta+2*turn*iv.pi),sign,turn,(physical,x,y,lo,hi,sign,turn)

def radial_test(P,m):
    O,A=map(exact,(m['pvec'],m['axis']))
    W=sub(P,O);aa=dot(A,A);z=dot(W,A)
    r2=dot(W,W)-z*z/aa
    R,=exact(m['radius']);assert R>0 and r2>=0
    if m['type']=='CYLINDER':return [('cylinder',int(r2>R*R)-int(r2<R*R))]
    a,=exact(m['sin_half_angle']);b,=exact(m['cos_half_angle']);assert b
    x,y=sqrtbin(aa)
    out=[]
    for sign in (1,-1):
        lo,hi=sorted((R+sign*z*a/(b*x),R+sign*z*a/(b*y)))
        if lo<=0:out.append((sign,'nonpositive sheet refused'))
        else:out.append((sign,1 if r2>hi*hi else -1 if r2<lo*lo else 'overlap'))
    return out

prev=json.load(open(sys.argv[2])); checked=json.load(open(sys.argv[3]))
current=json.load(sys.stdin); assert len(prev)==len(current)==1
C=Counter(); result=[]; axial=[]; radial=[]
for f,g in zip(prev,current,strict=True):
    for rr,z in zip(f['side'],g['side'],strict=True):
        source=z.pop('rawSource')
        assert rr==z
        data=bytes.fromhex(source['params']); h=words(source['params']); p=exact(source['chart'])
        N=z['samples']; assert len(p)==3*N and len(h)==2*N
        A,B=source['carriers']; assert A['index']==z['order'][1][2] and B['index']!=A['index']
        hits=[]; c=z['intersection']
        for row in range(N):
            P=p[3*row:3*row+3]
            if (c,row) in ((1881,2),(3192,0)):radial.append([c,row,radial_test(P,A),radial_test(P,B)])
            for mode,m in [('own',A),('competing blend-side analytic',B)]:
                for kind,v,sign,turn,rational in model(P,m,mode,C):
                    opts=((sign,v,rational),) if kind.startswith('angle') else ((1,v,rational),(-1,(-v[1],-v[0]),(-rational[1],-rational[0])))
                    for k,q,rq in opts:
                        for j in (0,1):
                            w=h[2*row+j]; a=cell(w)
                            prefix=mode+' '+kind
                            if a is None:
                                C[prefix+' zero/null/nonfinite']+=1;continue
                            C[prefix+' comparisons']+=1
                            state='strict' if in_cell(q,a) else 'overlap' if overlap(q,a) else 'excluded'
                            C[prefix+' '+state]+=1
                            if state=='excluded':continue
                            if kind.startswith('angle'):
                                physical,x0,y0,l0,h0,sg,tr=rq
                                yl,yh=sorted((y0/l0,y0/h0)) if physical else (y0,y0)
                                ends=[fns['atan2'](y,x0,64)for y in {yl,yh}]
                                bound=(min(v[0]for v in ends),max(v[1]for v in ends))
                                rq=fns['add'](fns['scl'](bound,sg),fns['scl'](fns['pi'](64),2*tr))
                            assert state=='strict' and in_cell(rq,a)
                            off=16*row+8*j
                            displaced=[i for i in (-4,-2,2,4) if 0<=off+i and off+i+8<=len(data)]
                            n=sum(bool(overlap(q,cell(data[off+i:off+i+8])) or overlap(rq,cell(data[off+i:off+i+8]))) for i in displaced)
                            endian=bool(overlap(q,cell(w[::-1])) or overlap(rq,cell(w[::-1])))
                            C[prefix+' displaced comparisons']+=len(displaced)
                            C[prefix+' displaced overlap']+=n
                            C[prefix+' reversed endian comparisons']+=1
                            C[prefix+' reversed endian overlap']+=endian
                            hits.append([row,j,mode,kind,k,turn,state,n,endian,z['uv'][0]+off])
                            if state=='strict' and mode=='own' and kind.startswith('axial'):axial.append((c,row,j,kind,k))
        result.append([c,N,A['type'],A['index'],B['type'],B['index'],hits])
    assert f==g
names=('axialDot','axialDistance','axialAffine')
assert sorted(axial)==sorted((c,row,j,names[mo],sign)for c,_,rows,_ in checked['rows'] for row,j,mo,sign in rows)
print(json.dumps({'counts':C,'records':result,'pointOnSupportControls':radial},sort_keys=True,separators=(',',':')))
