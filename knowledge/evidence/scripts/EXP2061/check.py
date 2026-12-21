from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import math
import struct
import sys

ctx={};p=Path(sys.argv[1]);exec(compile(p.read_text().split('items=json.load(sys.stdin)',1)[0],str(p),'exec'),ctx)
basis=ctx['bs_basis'];deboor=ctx['deboor'];sub=ctx['sub'];dot=ctx['dot'];cross=ctx['cross']
NULL=-3.14158e13

def words(span):
    b=bytes.fromhex(span[2]);return tuple(struct.unpack('>'+str(len(b)//8)+'d',b))

def unpack(a):
    n,d,k=a['n'],a['degree'],a['nKnots'];kw=words(a['knots']);m=a['mult']
    assert len(kw)==len(m)>=k and all(x in (0,NULL)for x in kw[k:]) and not any(m[k:])
    z=tuple(Q(x)for x in kw[:k]);assert all(x!=NULL for x in kw[:k]) and z==tuple(sorted(set(z)))
    assert all(0<x<=d+1 for x in m[:k])
    K=tuple(z0 for z0,v in zip(z,m) for _ in range(v));assert len(K)==n+d+1
    occ=[i for i in range(d,n)if K[i]<K[i+1]]
    orig=words(a['original']);ext=words(a['extended'])
    return K,d,n,occ,[tuple(Q(x) for x in t)if len(t)==2 and all(x!=NULL and math.isfinite(x)for x in t) else None for t in (orig,ext)]

def bin(q):
    if q==0:return None
    t,d=abs(q.numerator),q.denominator
    e=t.bit_length()-d.bit_length()
    if (t < d<<e if e>=0 else t<<(-e)<d):e-=1
    assert Q(2)**e<=abs(q)<Q(2)**(e+1)
    return [e,e+1]

def component(r):
    A=[unpack(x) for x in r['axes']]
    U,p,nu,uo,_=A[0];V,q,nv,vo,_=A[1]
    assert r['dim']==(4 if r['rat'] else 3)
    cw=words(r['controls']);assert len(cw)==nu*nv*r['dim'] and all(math.isfinite(x) and x!=NULL for x in cw)
    C=[tuple(Q(x)for x in cw[i:i+r['dim']]) for i in range(0,len(cw),r['dim'])]
    if not r['rat']:C=[(*x,Q(1))for x in C]
    assert all(x[3]>0 for x in C)

    def evaluate(i,u,j,v):
        bu,du=basis(U,p,i,u);bv,dv=basis(V,q,j,v)
        P=[C[z*nv+j-q:z*nv+j+1] for z in range(i-p,i+1)]
        def sum_b(a,b):
            return tuple(sum(w*x*r[d][c] for w,r in zip(a,P)for d,x in enumerate(b))for c in range(4))
        H=sum_b(bu,bv); assert H==deboor(U,p,i,u,[deboor(V,q,j,v,row) for row in P])
        assert H[3]>0
        pos=tuple(x/H[3]for x in H[:3])
        der=[]
        for D in (sum_b(du,bv),sum_b(bu,dv)):
            der.append(tuple((D[j]*H[3]-D[3]*H[j])/(H[3]*H[3])for j in range(3)))
        return pos,der,H

    axes=[]
    for axis,(G,d,g,occ,alts) in enumerate(A):
        flags=r['axes'][axis]
        if not flags['periodic']:
            axes.append(dict(closed=flags['closed'],periodic=False,degree=d,transverseDegree=A[1-axis][1],tests={}))
            continue
        base=(G[d],G[g]);h1,e1=alts
        # Do not expand a claimed periodic interval or wrap coordinates.
        test={}
        for name,ab in (('canonical',base),('original',h1),('extended',e1)):
            if ab is None or not base[0]<=ab[0]<ab[1]<=base[1]:
                test[name]='absent or outside occupied basis'
            else:
                test[name]=ab
        H,k,otherN,others,_=A[1-axis]
        result={}
        for mode,ab in test.items():
            if isinstance(ab,str):
                result[mode]={'status':ab};continue
            if mode!='canonical' and ab==base:
                result[mode]={'status':'same endpoints as canonical'};continue
            lo,hi=ab
            i0=next(i for i in occ if G[i]<=lo<G[i+1]);i1=next(i for i in occ if G[i]<hi<=G[i+1])
            M=6*k+1; P=Counter(); witnessed=None; worse=Q(0); worstD=Q(0)
            strict=[]
            for j in others:
                cert={}
                for m in range(M+2):
                    v=H[j]+(H[j+1]-H[j])*Q(m,M+1)
                    a,aD,A0=evaluate(i0,lo,j,v) if axis==0 else evaluate(j,v,i0,lo)
                    b,bD,A1=evaluate(i1,hi,j,v) if axis==0 else evaluate(j,v,i1,hi)
                    z=sub(a,b);w=sub(aD[axis],bD[axis])
                    z2=dot(z,z);w2=dot(w,w)
                    P['rows']+=1;P['exactPosition']+=not z2;P['exactSameAxisDerivative']+=not w2
                    if not z2:
                        n0,n1=cross(*aD),cross(*bD)
                        if any(n0) and any(n1):
                            P['bothRegularOnPositionMatch']+=1
                            P['differentTangentPlaneOnPositionMatch']+=bool(any(cross(n0,n1)))
                    if k==1 and m in (0,(M+1)//2,M+1):
                        cert[m]=(tuple(A0[x]*A1[3]-A1[x]*A0[3]for x in range(3)),A0[3],A1[3])
                    if z2 and witnessed is None:witnessed=(j,m,M+1)
                    worse=max(worse,z2);worstD=max(worstD,w2)
                if k==1:
                    l,m,h=[cert[i]for i in (0,(M+1)//2,M+1)]
                    scores=[]
                    for v in range(3):
                        a,b,c=l[0][v],2*m[0][v]-(l[0][v]+h[0][v])/2,h[0][v]
                        if min(a,b,c)>0 or max(a,b,c)<0:
                            scores.append((min(map(abs,(a,b,c)))/(max(l[1],h[1])*max(l[2],h[2])),v,1 if a>0 else -1))
                    if scores:
                        lb,a,g0=max(scores)
                        strict.append((j,a,g0,bin(lb*lb)))
            result[mode]={'status':'position differs'if witnessed else 'entire position seam agrees',
                          'axisCellLimits':[i0,i1],'transverseCells':len(others),'checks':P,
                          'firstNonzeroPositionWitness':witnessed,'pointwiseSeparatedTransverseCells':strict,'largestCheckedGapSquaredBin':bin(worse),
                          'largestCheckedDerivativeGapSquaredBin':bin(worstD)}
        axes.append(dict(closed=flags['closed'],periodic=flags['periodic'],degree=d,transverseDegree=k,tests=result))
    return {k:r[k]for k in ('h','code','cfg','kind','sourceHash','face','rawFace','rawBody','rawOwner','surface','nurbs') }|dict(axes=axes)

rows=json.load(sys.stdin)
result=[component(r)for r in rows]
print(json.dumps(result,separators=(',',':'),sort_keys=True))
