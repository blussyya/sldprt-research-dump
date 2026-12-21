from collections import Counter,defaultdict
from fractions import Fraction as F
from math import inf,nextafter
from pathlib import Path
import json
import lzma
import struct
import sys

S=Path(sys.argv[1]);p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
old=json.load(lzma.open(S/'EXP2162/proof.json.xz'))
need={(q['key'][0],q['key'][1],q['key'][2],q['key'][3]):q for q in old['results'] if q['constantDistance']}
assert len(need)==309

def cell(w):
    z=struct.unpack('>d',bytes.fromhex(w))[0]
    if not z:
        q=F(2)**-1075
        return (-q,q,True,True)
    f=F(z);a=nextafter(z,-inf);b=nextafter(z,inf)
    assert a not in (-inf,inf) and b not in (-inf,inf)
    include=int(w,16)%2==0
    return ((F(a)+f)/2,(f+F(b))/2,include,include)

def check_contains(iv,v):
    lo,hi,l,r=iv
    return lo<v<hi or v==lo and l or v==hi and r

def project(words,K):
    lo=hi=F(0);a=b=True
    for w,k in zip(words,K):
        if not k:continue
        L,H,c,d=cell(w)
        if k<0:L,H,c,d=H,L,d,c
        lo+=k*L;hi+=k*H;a=a and c;b=b and d
    return (lo,hi,a,b)

def compare(a,b):
    lo=max(a[0],b[0]);hi=min(a[1],b[1])
    if lo>hi:return 'closedCellsSeparated'
    if lo<hi:return 'sharedInterior'
    both=check_contains(a,lo) and check_contains(b,lo)
    return 'sharedAttainableBoundary' if both else 'closedCellsTouchButEvenTieRejects'

counts=defaultdict(Counter);group=defaultdict(Counter);out=[]
for z in json.load(sys.stdin):
 for r in z['rims']:
    for u in r['uses']:
        k=(z['h'],r['edge'],u['fin'],u['face'])
        if k not in need:continue
        q=need.pop(k);C0=r['source'];K0=u['surface'];t=K0['type']
        assert z['expanded']==q['frame'] and K0['id']==q['surface']
        if t=='PLANE':
            assert q['constantDistance']['model']=='geometricPlaneAndRawCircle'
            M,N,X=[v(C0,k)for k in ('centre','normal','x_axis')]
            P,K=v(K0,'pvec'),v(K0,'normal')
            assert not any(cross(N,K)) and not dot(K,X) and not dot(K,cross(N,X))
            assert dot(K,sub(M,P))
            ans=compare(project(C0['vals']['centre'],K),project(K0['vals']['pvec'],K))
        else:
            assert t=='CYLINDER' and q['constantDistance']['model']=='geometricCircleAndCylinder'
            assert v(C0,'radius')!=v(K0,'radius')
            ans=compare(cell(C0['vals']['radius'][0]),cell(K0['vals']['radius'][0]))
            assert ans in ('closedCellsSeparated','closedCellsTouchButEvenTieRejects')
        counts[t][ans]+=1;group[z['group']][t+'_'+ans]+=1
        out.append(dict(key=k,type=t,frame=z['expanded'],group=z['group'],code=z['code'],
                        localResult=ans))
assert not need and len(out)==309
# Adjacent radius cells share a closed midpoint but only its even stored value owns it.
a='3ff0000000000000';b='3ff0000000000001';c='3ff0000000000002'
assert compare(cell(a),cell(b))=='closedCellsTouchButEvenTieRejects'
assert compare(cell(a),cell(c))=='closedCellsSeparated'
assert compare(cell(a),cell(a))=='sharedInterior'
print(json.dumps(dict(counts=counts,byCorpus=group,results=out),sort_keys=True,separators=(',',':')))
