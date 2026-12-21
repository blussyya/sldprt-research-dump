from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import sys

ctx={}
p=Path(sys.argv[1]);exec(compile(p.read_text().split('items=json.load(sys.stdin)',1)[0],str(p),'exec'),ctx)
U0=ctx['unpack'];W=ctx['floats'];B=ctx['bs_basis'];D=ctx['deboor'];dot=ctx['dot'];sub=ctx['sub'];cross=ctx['cross']

def bin(q):
    if q==0:return None
    n,d=abs(q.numerator),q.denominator
    k=n.bit_length()-d.bit_length()
    if (n < d<<k if k>=0 else n<<(-k)<d):k-=1
    assert Q(2)**k<=abs(q)<Q(2)**(k+1)
    return [k,k+1]


def add(x,y):
    return tuple(a+b for a,b in zip(x,y))


def scale(x,k):
    return tuple(a*k for a in x)


def one(r):
    U,p,nu,i,u0,ext=U0(r['axes'][0]);V,q,nv,j,v0,ve=U0(r['axes'][1]);assert (p,q)==(3,1)
    assert r['dim']==3 and not r['rat']
    flat=W(r['controls'][2]);P=[flat[i:i+3]for i in range(0,len(flat),3)]
    u,v=U[i:i+2]; a,b=V[j:j+2]
    if u==u0[1]:
        T=u;end=v; peer=next(k for k in range(i-1,p-1,-1) if U[k]<U[k+1]); side='upper'
        assert U[peer+1]==T
    else:
        assert v==u0[0];T=v;end=u;peer=next(k for k in range(i+1,nu) if U[k]<U[k+1]); side='lower'
        assert U[peer]==T
    def segment(k,Y,X0):
        a0, a1=B(U,p,k,Y);b0,b1=B(V,q,j,X0)
        l=[P[n*nv+j-q:n*nv+j+1]for n in range(k-p,k+1)]
        def sm(a,b):
            return tuple(sum(x*y*r[d][c] for x,r in zip(a,l)for d,y in enumerate(b))for c in range(3))
        val=sm(a0,b0)
        assert val==D(U,p,k,Y,[D(V,q,j,X0,row)for row in l])
        return val,sm(a1,b0),sm(a0,b1)

    end_diffs=[];angles=[];intersection=[]
    for w in (a,b):
        m,du,dv=segment(i,T,w); z,du0,dv0=segment(peer,T,w)
        assert m==z and dv==dv0
        N=cross(du,dv); N0=cross(du0,dv0)
        assert any(N) and any(N0)
        cr=cross(N,N0)
        angles.append(bin(dot(cr,cr)/(dot(N,N)*dot(N0,N0))))
        df=scale(sub(du,du0),end-T)
        explicit,_,_=segment(i,end,w)
        fallback=add(z,scale(du0,end-T))
        assert sub(explicit,fallback)==df
        end_diffs.append(df)
        # The hull bound is attained at the far-edge corner with larger norm.
        intersection.append(bin(dot(df,df)))
    bound=max(dot(d,d)for d in end_diffs)
    floor=min(dot(d,d)for d in end_diffs)
    assert bound>0
    controls=0
    for u0 in (Q(1,4),Q(1,2),Q(3,4)):
        for v0 in (Q(1,4),Q(1,2),Q(3,4)):
            p0=T+u0*(end-T);q0=a+v0*(b-a)
            x,_,_=segment(i,p0,q0);y,dy,_=segment(peer,T,q0)
            difference=sub(x,add(y,scale(dy,p0-T)))
            pred=scale(add(scale(end_diffs[0],1-v0),scale(end_diffs[1],v0)),u0)
            assert difference==pred and dot(difference,difference)<=bound
            controls+=1
    return dict(face=r['face'],nativeSurface=r['surface'],frame=r['frame'],
       stream=r['stream'],streamHash=r['streamHash'],frameHash=r['frameHash'],
       cell=[i,j],side=side,controlChecks=controls,cornersSquaredBins=intersection,
       maxSquaredBin=bin(bound),minCornerSquaredBin=bin(floor),sineSquaredAngleBins=angles)
a=json.load(sys.stdin);out=[one(r)for r in a]
assert len(out)==22
print(json.dumps(out,separators=(',',':'),sort_keys=True))
