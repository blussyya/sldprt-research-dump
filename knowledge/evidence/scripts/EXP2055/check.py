from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import math
import struct
import sys

base=Path(sys.argv[1]);ctx={}
exec(compile(base.read_text().split('items=json.load(sys.stdin)',1)[0],str(base),'exec'),ctx)
bs_basis=ctx['bs_basis'];unpack=ctx['unpack'];deboor=ctx['deboor'];cross=ctx['cross'];dot=ctx['dot'];sub=ctx['sub'];floats=ctx['floats']

def quad_corner(U,p,ui,V,q,vi,net,nv,u,v):
    return deboor(U,p,ui,u,[deboor(V,q,vi,v,net[i*nv+vi-q:i*nv+vi+1])for i in range(ui-p,ui+1)])

def in_quad(P,n,e):
    if dot(sub(P,e[0]),n):return 'offPlane'
    S=[dot(cross(sub(e[(j+1)%4],e[j]),sub(P,e[j])),n)for j in range(4)]
    if any(t<0 for t in S):return 'outsideQuad'
    return 'boundary' if 0 in S else 'insideQuad'

def power_bin(r):
    if not r:return None
    n,d=abs(r.numerator),r.denominator
    e=n.bit_length()-d.bit_length()
    if (n < d<<e if e>=0 else n<<(-e)<d):e-=1
    assert Q(2)**e<=abs(r)<Q(2)**(e+1)
    return [e,e+1]


def u_steps(a,b):
    def ordered(q):
        j=struct.unpack('>Q',struct.pack('>d',float(q)))[0]
        return (1<<64)-1-j if j>>63 else j+(1<<63)
    return abs(ordered(a)-ordered(b))


def sums(r):
    U,p,nu,ui,orig,ext=unpack(r['axes'][0]);V,q,nv,vi,Vorig,Vext=unpack(r['axes'][1])
    assert r['dim']==3 and not r['rat'] and (p,q)==(3,1)
    raw=floats(r['controls'][2]);net=[raw[i:i+3]for i in range(0,len(raw),3)]
    a,b=U[ui:ui+2];c,d=V[vi:vi+2]
    corners=[quad_corner(U,p,ui,V,q,vi,net,nv,u,v)for u,v in ((a,c),(b,c),(b,d),(a,d))]
    C=tuple(corners); n=cross(sub(C[1],C[0]),sub(C[3],C[0]));assert any(n)
    assert all(not dot(sub(P,C[0]),n) for P in C)
    signs=[dot(cross(sub(C[(j+1)%4],C[j]),sub(C[(j+2)%4],C[(j+1)%4])),n)for j in range(4)]
    assert all(t>0 for t in signs)
    if b==orig[0]:
        interior=next(j for j in range(ui+1,nu) if U[j]<U[j+1]);anchor=b;assert U[interior]==b
    else:
        assert a==orig[1];interior=next(j for j in range(ui-1,p-1,-1) if U[j]<U[j+1]);anchor=a;assert U[interior+1]==a
    out=[];counts=Counter()
    def eval_tangent(u,v):
        b0,d0=bs_basis(U,p,interior,anchor);bv,_=bs_basis(V,q,vi,v)
        panel=[[net[i*nv+j]for j in range(vi-q,vi+1)]for i in range(interior-p,interior+1)]
        return tuple(sum((a+(u-anchor)*da)*b*row[j][i] for a,da,row in zip(b0,d0,panel) for j,b in enumerate(bv))for i in range(3))

    def eval_ctl(u,v):
        if not all(math.isfinite(x) and x!=-3.14158e13 for x in (u,v)):return None
        u,v=Q(u),Q(v)
        if a<=u<=b and c<=v<=d:return quad_corner(U,p,ui,V,q,vi,net,nv,u,v)
        return None
    for e in r['edgeData']:
        pat=dict(edge=e['edge'],fin=e['fin'],peer=e['peer'],carrierOwned=e['owned'])
        actual=[floats(x[2]) for _,x in e['positions']]
        assert len(set(actual))==2
        P=[in_quad(x,n,C)for x in actual]
        counts['sourcePointUses']+=2
        for i in P: counts['facePoint_'+i]+=1
        pat['pointQuad']=P
        if 'line' in e:
            R,D=[floats(x[2])for x in e['line']];assert any(D)
            pat['linePointChecks']=[not any(cross(sub(X,R),D))for X in actual]
            pat['wholeSegmentInQuad']=all(pat['linePointChecks']) and set(P)<= {'boundary','insideQuad'}
            counts['lineSegmentInQuad']+=pat['wholeSegmentInQuad']
        else:
            raw=bytes.fromhex(e['uv'][2]);A=struct.unpack('>'+str(4*e['count'])+'d',raw)
            rawP=bytes.fromhex(e['xyz'][2]);B=struct.unpack('>'+str(3*e['count'])+'d',rawP)
            best=[]
            for j in range(e['count']):
                u,v=A[4*j+2*e['slot']:4*j+2*e['slot']+2]
                counts['orderedSamplePairs']+=1
                if not all(math.isfinite(x) and x!=-3.14158e13 for x in (u,v)):
                    counts['nullOrNonfiniteSamplePair']+=1;continue
                u,v=Q(u),Q(v)
                near=a<=u<=b and c<=v<=d
                ext_only=not orig[0]<=u<=orig[1]
                counts['numericPairInClosedExtensionCell']+=near
                counts['numericPairStrictlyOutsideOriginalU']+=near and ext_only
                if not near:continue
                x=quad_corner(U,p,ui,V,q,vi,net,nv,u,v)
                old=tuple(Q(v0)for v0 in B[3*j:3*j+3])
                good=x==old
                bits=rawP[24*j:24*j+24]
                rounded=struct.pack('>3d',*map(float,x))==bits
                tangent=eval_tangent(u,v)
                tangentRounded=struct.pack('>3d',*map(float,tangent))==bits
                alternative=[]
                def test(pair,vs):
                    t=eval_ctl(*pair)
                    if t is not None and struct.pack('>3d',*map(float,t))==bits:alternative.append(vs)
                test((v,u),'swap')
                test(A[4*j+2*(1-e['slot']):4*j+2*(1-e['slot'])+2],'otherSupport')
                for q0 in (-1,1):
                    k=j+q0
                    if 0<=k<e['count']:
                        test(A[4*k+2*e['slot']:4*k+2*e['slot']+2],f'row{q0:+}')
                for shift in (-4,-2,2,4):
                    origin=32*j+16*e['slot']+shift
                    if 0<=origin and origin+16<=len(raw):
                        test(struct.unpack_from('>2d',raw,origin),f'byte{shift:+}')
                pf=[exact_source==x for exact_source in actual]
                best.append(dict(row=j,strictOutsideOriginalU=ext_only,exact=good,roundedBits=rounded,actual=pf,tangentEqual=tangent==x,tangentRounded=tangentRounded,alternate=alternative,
                                 uDistanceBin=power_bin(u-anchor),uStep=u_steps(u,anchor),
                                 explicitTangentSquaredBin=power_bin(dot(sub(x,tangent),sub(x,tangent)))))
                counts['exactOrderedPair']+=good
                counts['roundedOrderedPair']+=rounded
                counts['actualFINAtOrderedPair']+=any(pf)
                counts['tangentEqualsExplicit']+=tangent==x
                counts['tangentRoundedBits']+=tangentRounded
                counts['alternateRoundedBits']+=len(alternative)
                counts['exclusiveExplicitRoundTrip']+=rounded and not tangentRounded and not alternative
            pat['chart']=e['chart'];pat['data']=e['data'];pat['slot']=e['slot'];pat['tested']=best
        out.append(pat)
    return dict(face=r['face'],surface=r['surface'],frame=r['frame'],tile=[ui,vi],counts=counts,rows=out)

x=json.load(sys.stdin);out=[sums(r)for r in x]
print(json.dumps(out,sort_keys=True,separators=(',',':')))
