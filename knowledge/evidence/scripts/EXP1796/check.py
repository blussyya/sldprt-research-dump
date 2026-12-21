"""Test the two untouched type-3 sample words against three axial formulas."""
from collections import Counter
from fractions import Fraction as Q
from math import inf,isfinite,nextafter
from pathlib import Path
import json,struct,sys

p=Path(sys.argv[1])/'EXP1791/check.py'; s=p.read_text()
ns={};exec(compile(s[:s.index('def test(')],str(p),'exec'),ns)
exact,dot,cross,minus,sqrt_bin=[ns[n] for n in ('exact','dot','cross','minus','sqrt_bin')]
null=bytes.fromhex('c2bc928f996e0000')
def words(hextext):
    b=bytes.fromhex(hextext)
    assert len(b)%8==0
    return tuple(b[j:j+8] for j in range(0,len(b),8))
def cell(raw):
    if raw==null:return None
    x,=struct.unpack('>d',raw)
    if not isfinite(x) or not x:return None
    lo,hi=nextafter(x,-inf),nextafter(x,inf)
    if not isfinite(lo) or not isfinite(hi):return None
    a,b=(Q(lo)+Q(x))/2,(Q(x)+Q(hi))/2
    return a,b
def matches(v,raw):
    c=cell(raw)
    return bool(c and c[0]<v[0]<=v[1]<c[1])
def normalize(p,QB):
    zz=[p/QB[0],p/QB[1]]
    return min(zz),max(zz)
prev=json.load(open(sys.argv[2]))
rows=json.load(sys.stdin)
assert len(prev)==len(rows)==1
result=[]; counts=Counter()
for f,g in zip(prev,rows):
    for cell0,cell1 in zip(f['side'],g['side'],strict=True):
        src=cell1.pop('rawSource')
        assert cell0==cell1
        O,A,X=map(exact,(src['origin'],src['axis'],src['reference']))
        Y=cross(A,X)
        V=dot(A,A); D=dot(X,cross(Y,A))
        assert V>0 and D>0
        qb=sqrt_bin(V,190)
        qbHigh=sqrt_bin(V,250)
        p,h=words(src['chart']),words(src['params'])
        assert len(p)==3*cell1['samples'] and len(h)==2*cell1['samples']
        hit=[]; physical=[]
        allWords=bytes.fromhex(src['params'])
        for j in range(cell1['samples']):
            xyz=exact(b''.join(p[3*j:3*j+3]).hex()); W=minus(xyz,O)
            v=dot(W,A); raw=dot(X,cross(Y,W))/D
            f64=[(v,v),normalize(v,qb),(raw,raw)]
            for c in range(2):
                word=h[2*j+c]
                for k,ab in enumerate(f64):
                    for side in (1,-1):
                        val=ab if side>0 else (-ab[1],-ab[0])
                        counts['candidates']+=1
                        if matches(val,word):
                            counts['match']+=1
                            hit.append([j,c,k,side])
                            w=16*j+8*c
                            assert (k!=1 or (side==1 and matches(normalize(v,qbHigh),word)))
                            for shift in [-4,-2,2,4]:
                                if 0<=w+shift and w+shift+8<=len(allWords):
                                    counts['shiftTrials']+=1
                                    if matches(val,allWords[w+shift:w+shift+8]):counts['shiftMatches']+=1
                            counts['reverseEndianTrials']+=1
                            if matches(val,word[::-1]):counts['reverseEndianMatches']+=1
                            if k==0:
                                assert not matches(val,h[2*j+1-c])
                                physical.append([j,c,cell1['uv'][0]+w,8])
        result.append([cell1['intersection'],cell1['samples'],hit,physical])
    assert f==g
print(json.dumps(dict(counts=counts,rows=result),sort_keys=True,separators=(',',':')))

