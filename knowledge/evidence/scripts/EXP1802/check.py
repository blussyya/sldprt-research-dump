"""Evaluate held-out finite p-curves on unchanged literal unit planes."""
from fractions import Fraction as Q
from hashlib import sha256
from collections import Counter
from pathlib import Path
import json,lzma,sys

p=Path(sys.argv[1])/'EXP1745/check.py'; s=p.read_text()
ns={};exec(compile(s[:s.index('def evaluate(')],str(p),'exec'),ns)
bits,num,boor,cox=[ns[v] for v in ('bits','num','boor_coeff','independent_basis')]
p0=Path(sys.argv[1])/'EXP1791/check.py';s0=p0.read_text()
nv={};exec(compile(s0[:s0.index('def test(')],str(p0),'exec'),nv)
cross,dot=[nv[k] for k in ('cross','dot')]
def grab(x):
    return tuple(map(num,bits(x)))
def phase(shape):
    a,b=shape['flags']; p,dim,n,k=shape['n']
    if a:return 'periodic native p-curve',None
    if dim!=2+int(b) or not (1<=p<n):return 'unsupported dimension or degree',None
    C=grab(shape['C']); ks=grab(shape['K']); m=shape['M']
    if len(C)!=n*dim or len(ks)!=k or len(m)!=k or any(u is None for u in (*C,*ks)):
        return 'invalid control or knot range',None
    if any(x>=y for x,y in zip(ks,ks[1:])) or any(not 1<=v<=p+1 for v in m):return 'invalid knot sequence',None
    K=tuple(x for x,M in zip(ks,m) for _ in range(M))
    if len(K)!=n+p+1 or K[p]>=K[n]:return 'invalid knot count or domain',None
    controls=[C[i:i+dim] if b else C[i:i+dim]+(Q(1),) for i in range(0,len(C),dim)]
    if any(v[2]<=0 for v in controls):return 'nonpositive native weight',None
    O,A,X=list(map(grab,shape['plane']));Y=cross(A,X)
    if any(u is None for xyz in (O,A,X) for u in xyz):return 'nonfinite plane frame',None
    if dot(A,A)!=1 or dot(X,X)!=1 or dot(A,X)!=0:return 'non-orthonormal plane frame',None
    t0,t1=[grab(x)[0] for x in shape['p']]
    if t0 is None or t1 is None or not K[p]<=min(t0,t1)<max(t0,t1)<=K[n]:
        return 'trim outside literal knot domain',None
    xyz=[[grab(x) for x in shape[z]] for z in ('xyz','fin')]
    a=(p,n,K,(K[p],K[n]),(K[p],K[n]))
    def evaluate(t):
        z=boor(a,t);y=cox(a,t);assert z==y
        i,w=z
        P=tuple(sum(c*V[k] for V,c in zip(controls[i:i+len(w)],w)) for k in range(3))
        assert P[2]>0
        u,v=P[0]/P[2],P[1]/P[2]
        return tuple(o+u*x+v*y for o,x,y in zip(O,X,Y))
    vals=[evaluate(t) for t in [t0,t1]]
    c=Counter(K)
    continuous=all(v<=p for x,v in c.items() if min(t0,t1)<x<max(t0,t1))
    original=shape.get('peerPlane')
    peerSigns=None
    if original:
        op,np=[grab(original[k]) for k in ('O','N')]
        assert dot(np,np)>0
        peerSigns=[(u>0)-(u<0) for z in vals for u in [dot(tuple(x-y for x,y in zip(z,op)),np)]]
    literal={k:shape[k] for k in ('flags','n','M')}
    literal.update({k:shape[k][2] for k in ('C','K')})
    literal.update({k:[x[2] for x in shape[k]] for k in ('plane','p','xyz','fin')})
    fingerprint=sha256(json.dumps(literal,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    result={'peerPlane':original['i'] if original else None,'peerPlaneSigns':peerSigns,'literalGeometryWordsSHA256':fingerprint,'degree':p,'rational':b,'spans':sum(max(x,min(t0,t1))<min(y,max(t0,t1)) for x,y in zip(K,K[1:])),
       'continuous':continuous,'matchesTrim':[x==y for x,y in zip(vals,xyz[0])],
       'matchesFIN':[x==y for x,y in zip(vals,xyz[1])],
       'matchesReversedFIN':[x==y for x,y in zip(vals,xyz[1][::-1])],
       'endpointsDistinct':vals[0]!=vals[1],
       'exactNativeFinitePlaneTrace':continuous and vals[0]!=vals[1] and vals==xyz[0]==xyz[1]}
    return None,result
new=json.load(sys.stdin)
with lzma.open(sys.argv[2]) as f:old=json.load(f)
out=[]; counts=Counter()
for a,b in zip(new,old,strict=True):
    for e in a['edges']:
        for q in e[3]:
            source=q.pop()
            if source is None:continue
            assert q[6]=='PLANE' and (q[-2][2:]==[True,True] or (e[0]==1249 and q[2]==1509))
            why,got=phase(source)
            summary={'file':a['h'],'code':a['code'],'config':a['config'],'edge':e[0],'body':e[1],
               'fin':q[0],'peer':q[1],'trim':q[2],'face':q[4],'plane':q[5],'pcurve':source['nurbs']}
            if why:counts[why]+=1;out.append(summary|{'refused':why})
            else:
                counts['admitted']+=1;counts['exact']+=got['exactNativeFinitePlaneTrace']
                counts['finiteEndpointPairs']+=sum(got['matchesFIN'])
                out.append(summary|got)
    assert a==b
assert len(out)>=8
print(json.dumps(dict(counts=counts,rows=out),separators=(',',':'),sort_keys=True))

