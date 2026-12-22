from fractions import Fraction as Q
from collections import Counter
from hashlib import sha256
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
def dot(x,y): return sum(a*b for a,b in zip(x,y))
def sqdist(O,N,P):
    r=dot([a-b for a,b in zip(P,O)],N)
    return r*r/dot(N,N)
def exp(x):
    if not x:return None
    p=x.numerator.bit_length()-x.denominator.bit_length()
    return p-1 if x<Q(2)**p else p
out=[]
by={}
for v in a:
    b=prior[v['h']]
    assert all(v[k]==b[k] for k in ('group','code','cfg','stream','expandedDigest'))
    T=Counter(); data=[]
    for e,fin,face,plane,p,trim,vv in v['rows']:
        O,N,X=map(unpackq,p)
        assert dot(N,N)>0
        T['own plane uses']+=1
        T['nonunit normal']+=dot(N,N)!=1
        T['nonperpendicular reference']+=dot(N,X)!=0
        trimmed=[sqdist(O,N,unpackq(x)) for x in trim]
        T['saved trim XYZ exact own plane']+=sum(x==0 for x in trimmed)
        T['saved trim XYZ off own plane']+=sum(x!=0 for x in trimmed)
        if not vv:
            T['actual plane FIN uses with both vertex pointers null']+=1
        V=[]
        for id,node,x,word in vv:
            q=sqdist(O,N,unpackq(x))
            tol,=unpackq(word)
            assert tol>0
            T['literal vertex exact own plane']+=q==0
            T['literal vertex off own plane']+=q!=0
            T['literal vertex greater than own precision']+=q>tol*tol
            T['literal vertex equals own precision']+=q==tol*tol
            T['literal vertex strictly within own precision']+=q<tol*tol
            T['stored trim XYZ anywhere equals actual vertex bits']+=x in trim
            V.append([id,node,exp(q),q==0,q<=tol*tol])
        data.append([e,fin,face,plane,[exp(v) for v in trimmed],V])
    by.setdefault(v['group'],Counter()).update(T)
    out.append({'h':v['h'],'group':v['group'],'save':v['code'],'cfg':v['cfg'],'counts':T,'sourceCases':data})
controls=json.loads((S/'EXP2432/proof.json').read_bytes())
scope={(v['h'],e,f):[H,P,trim,V] for v in out for e,f,H,P,trim,V in v['sourceCases']}
n=0
for part in controls:
    for edge in part['rows']:
        for fin in edge['uses']:
            H,P,t,V=scope[part['h'],edge['edge'],fin['fin']]
            assert (H,P)==(fin['face'],fin['support'])
            assert [a[0] for a in V]==fin['vertices']
            assert [a[2] for a in V]==[u['squaredMetresExponent'] for u in fin['rawFinVsOwnSupport']]
            assert t==[u['squaredMetresExponent'] for u in fin['rawSavedTrimVsOwnSupport']]
            n+=2
assert n==40
print(json.dumps({'cohort':by,'earlierEndpointControlUses':n,'report':out},sort_keys=True,separators=(',',':')))
