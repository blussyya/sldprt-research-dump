from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import inf, isqrt, nextafter
import json
import struct
import sys

def read(ws):
    return [F(struct.unpack('>d',bytes.fromhex(w))[0]) for w in ws]
def vec(r,k):return read(r['vals'][k])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def mul(a,b):return [x*b for x in a]
def add(a,b):return [x+y for x,y in zip(a,b)]
def cross(a,b):return [a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3)]
def sign(a):return int(a>0)-int(a<0)
def orient(ch):
    assert ch in ('+','-')
    return 1 if ch=='+' else -1
def sq(a):return dot(a,a)

def cylinder(S,p):
    A,O=vec(S,'axis'),vec(S,'pvec')
    R,=vec(S,'radius')
    d=cross(sub(p,O),A)
    return sq(d)-R*R*sq(A)
def product(S,x,y):
    A=vec(S,'axis')
    return dot(cross(x,A),cross(y,A))
def range_rt(q):
    U=1<<320
    z=isqrt((q.numerator*U*U)//q.denominator)
    lo,hi=F(z,U),F(z+1,U)
    assert lo*lo<=q<hi*hi
    return lo,hi
def power(a):
    assert a>0
    n=a.numerator.bit_length()-a.denominator.bit_length()
    while F(2)**n>a:n-=1
    while F(2)**(n+1)<=a:n+=1
    return n
C=Counter()
result=[]
source=[r for r in json.load(sys.stdin) if r.get('edgeDetails')]
for obj in source:
    seen=[]
    sig=[]
    directions=set()
    for e in obj['edgeDetails']:
        c=e['curve'];f,g=e['list']
        C['allEdges']+=1
        for r in e['list']:
            C['surfaceOwner_matchesFace']+=r['surfaceOwner']==r['face']
            C['surfaceOwner_linksSibling']+=r['surfaceOwner']!=r['face']
        if c['type']=='CIRCLE':
            sides={r['surface']['type']:r for r in e['list']}
            assert sorted(sides)==['CYLINDER','PLANE']
            K,J=sides['CYLINDER']['surface'],sides['PLANE']['surface']
            O,N,X=[vec(c,k)for k in ('centre','normal','x_axis')]
            A,W=vec(K,'axis'),vec(K,'x_axis')
            R,=vec(c,'radius');rr,=vec(K,'radius')
            M,B=vec(J,'pvec'),vec(J,'normal')
            A0=vec(K,'pvec')
            agreeFrame=sq(N)==sq(X)==sq(A)==sq(W)==1 and not dot(N,X) and not dot(A,W)
            plane=not any(cross(N,B)) and bool(sq(B)) and not dot(sub(O,M),B)
            cyl=R==rr and not any(cross(N,A)) and not any(cross(sub(O,A0),A))
            if agreeFrame and plane and cyl:C['exactCapRing']+=1
            seen.append(dict(edge=e['e'],role='capCircle',literalFrame=agreeFrame,plane=plane,cylinder=cyl))
            continue
        assert c['type']=='ELLIPSE'
        sa,sb=f['surface'],g['surface']
        assert sa['type']==sb['type']=='CYLINDER'
        O,P=vec(sa,'pvec'),vec(sb,'pvec')
        A,B=vec(sa,'axis'),vec(sb,'axis')
        Xa,Xb=vec(sa,'x_axis'),vec(sb,'x_axis')
        assert sq(A)==sq(B)==sq(Xa)==sq(Xb)==1 and not (dot(A,B) or dot(Xa,A) or dot(Xb,B))
        R,=vec(sa,'radius')
        assert vec(sb,'radius')==[R] and R>0
        T=cross(A,B)
        M=add(O,mul(A,dot(sub(P,O),A)))
        assert sq(T)==1 and M==add(P,mul(B,dot(sub(O,P),B)))
        C0,N,X=[vec(c,k)for k in ('centre','normal','x_axis')]
        Y=cross(N,X)
        a,b=[vec(c,k)[0]for k in ('major_radius','minor_radius')]
        assert M==C0 and R==b and a>b and sq(X)>0 and sq(Y)>0 and not dot(X,N)
        assert not dot(X,T) and abs(dot(X,A))==abs(dot(X,B))>0 and not any(cross(Y,T))
        D=add(mul(A,sign(dot(X,A))),mul(B,sign(dot(X,B))))
        assert not any(cross(X,D)) and sq(D)==2
        for side,K in enumerate((sa,sb)):
            assert cylinder(K,M)==-R*R and product(K,D,D)==product(K,T,T)==1 and not product(K,D,T)
            assert product(K,X,X)/sq(X)==F(1,2) and product(K,Y,Y)/sq(Y)==1 and not product(K,X,Y)
            assert a*a/2!=R*R
        Ps=[read(r['point'])for r in (f,g)]
        assert {tuple(p0)for p0 in Ps}=={tuple(add(M,mul(T,R*i)))for i in (-1,1)}
        assert all(cylinder(K,p0)==0 for K in (sa,sb) for p0 in Ps)
        # Ordered FIN starts at the opposite FIN's vertex, as in EXP1992.
        halves=[-sign(dot(sub(Ps[1-i],M),Y))*orient(r['sense'])*orient(e['sense'])
                for i,r in enumerate((f,g))]
        assert halves[0]==halves[1] and halves[0] in (-1,1)
        extreme=tuple(mul(D,halves[0]))
        assert extreme not in directions
        directions.add(extreme)
        M0=add(M,mul(extreme,R))
        assert all(cylinder(K,M0)==0 for K in (sa,sb))
        # Modified semimajor radius is an exact sqrt(2) times a dyadic.
        aim2=2*R*R
        av=float(a)
        lo=(F(nextafter(av,-inf))+a)/2
        hi=(F(nextafter(av,inf))+a)/2
        nearest=lo*lo<aim2<hi*hi
        al,ah=range_rt(aim2)
        err=(al-a,ah-a)
        if err[1]<0:err=(-err[1],-err[0])
        p=power(err[0])
        assert F(2)**p<=err[0]<=err[1]<F(2)**(p+1)
        residuals=[a*a*sq(X)/2-R*R,R*R*(sq(Y)-1)]
        assert all(residuals)
        direction=[orient(r['sense'])*orient(e['sense']) for r in (f,g)]
        C['ellipse']+=1;C['exactAlternativeEnds']+=2;C['geometricSavedEndpoints']+=2
        C['rawAffineSavedEndpoints']+=0
        C['nearestMajorWord']+=nearest
        C['firstRawAffineSign_'+str(sign(residuals[0]))]+=1
        C['secondRawAffineSign_'+str(sign(residuals[1]))]+=1
        for r,K in ((f,sa),(g,sb)):
            i=r['surfaceOwner']
            if i!=r['face']:
                assert i in {u['face'] for x in obj['edgeDetails'] for u in x['list'] if u['surface']['id']==K['id']}
        sig.append([e['e'],c['vals'],sa['vals'],sb['vals'],[q['point']for q in (f,g)]])
        seen.append(dict(edge=e['e'],role='miterEllipse',directFins=[f['fin'],g['fin']],faces=[f['face'],g['face']],
                         surfaceOwners=[f['surfaceOwner'],g['surfaceOwner']],exactAlternativeEnds=True,
                         arcsAgreeOnOneHalf=True,halfRelativeToStoredMajor=halves[0],
                         positiveTrimDirection=direction,majorBeyondClosestBinary64=not nearest,
                         archivedGeometricMajorErrorPowerOfTwoMetres=p,savedRawAffineSigns=list(map(sign,residuals))))
    assert len(directions)==4 and {tuple(mul(y,-1)) for y in directions}==directions
    result.append(dict(fourNonduplicateAlternativeHalves=True,source=obj['h'],config=obj['config'],code=obj['code'],expanded=obj['expanded'],stream=obj['stream'],
                       boundaryInputDigest=sha256(json.dumps(sig,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                       checks=seen))
assert len(result)==2 and C['ellipse']==8 and C['allEdges']==16
print(json.dumps(dict(counts=C,correlatedMiterInputs=result[0]['boundaryInputDigest']==result[1]['boundaryInputDigest'],
                      cases=result),sort_keys=True,separators=(',',':')))
