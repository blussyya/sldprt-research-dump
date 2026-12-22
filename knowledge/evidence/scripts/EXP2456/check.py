from fractions import Fraction as Q
from collections import Counter
from pathlib import Path
from struct import unpack
import json,lzma,sys
S=Path(sys.argv[1])
a=json.load(sys.stdin)
prior={r['h']:r for r in json.load(lzma.open(S/'EXP2412/proof.json.xz'))}
assert len(a)==26
def unpackq(h):
    b=bytes.fromhex(h)
    return [Q.from_float(unpack('>d',b[i:i+8])[0]) for i in range(0,len(b),8)]
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def radius2(O,N,P):
    W=[a-b for a,b in zip(P,O)]
    return dot(W,W)-dot(W,N)**2/dot(N,N)
def exp(x):
    if not x:return None
    p=x.numerator.bit_length()-x.denominator.bit_length()
    return p-1 if x<Q(2)**p else p
def test(q,r,t):
    upper=q<(r+t)**2
    lower=r<t or q>(r-t)**2
    if upper and lower: return 'strictly within'
    if q==(r+t)**2 or r>=t and q==(r-t)**2:return 'exactly on bound'
    return 'above'
R=Q(1)
t=Q(1,8)
for A in ([0,0,Q(1)],[0,0,Q(2)]):
    for rho,status in [(Q(1),'strictly within'),(Q(7,8),'exactly on bound'),(Q(9,8),'exactly on bound'),
                       (Q(3,4),'above'),(Q(5,4),'above')]:
        q=radius2([0,0,0],A,[rho,0,Q(3,4)])
        assert q==rho*rho and test(q,R,t)==status
out=[]
by={}
for v in a:
    b=prior[v['h']]
    assert all(v[k]==b[k] for k in ('group','code','cfg','stream','expandedDigest'))
    T=Counter(v['seen']); data=[]
    for e,fin,face,cy,p,trim,vv in v['rows']:
        O,N,X,r=map(unpackq,p); r,=r
        assert dot(N,N)>0 and r>0
        T['nonunit axis']+=dot(N,N)!=1
        T['nonperpendicular reference']+=dot(N,X)!=0
        trimmed=[radius2(O,N,unpackq(x))-r*r for x in trim]
        T['saved trim XYZ exact cylinder']+=sum(x==0 for x in trimmed)
        T['saved trim XYZ off cylinder']+=sum(x!=0 for x in trimmed)
        if not vv:T['cylinder FIN use with both vertex pointers null']+=1
        V=[]
        for id,node,x,word in vv:
            q=radius2(O,N,unpackq(x));tol,=unpackq(word)
            assert q>=0 and tol>0
            status=test(q,r,tol)
            T['literal vertex exact own cylinder']+=q==r*r
            T['literal vertex off own cylinder']+=q!=r*r
            T['literal vertex radial clearance '+status+' own saved word']+=1
            T['stored trim XYZ anywhere equals actual vertex bits']+=x in trim
            V.append([id,node,exp(abs(q-r*r)),q==r*r,status])
        data.append([e,fin,face,cy,[exp(abs(q)) for q in trimmed],V])
    by.setdefault(v['group'],Counter()).update(T)
    out.append({'h':v['h'],'group':v['group'],'save':v['code'],'cfg':v['cfg'],'counts':T,'cases':data})
assert sum(t['distinct exact chart cylinder aliases'] for t in by.values())==2
print(json.dumps({'cohort':by,'report':out},sort_keys=True,separators=(',',':')))
