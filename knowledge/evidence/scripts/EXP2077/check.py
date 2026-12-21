"""Read literal absolute plane frames and test their exact stored transform."""
from base64 import b64decode
from collections import Counter,defaultdict
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import gzip,json,math,re,struct,sys

S,D,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
original=mode=='original'
T=bytes.fromhex('ffff01001600')+b'moAbsoluteRefPlnData_c'
U2=struct.Struct('<H')
def d(b,p,n):return struct.unpack_from('<'+'d'*n,b,p)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def signed_frame(b,q):
    if q<0 or q+186>len(b) or b[q+48]!=1:return None
    v=(*d(b,q,6),*d(b,q+49,9),*d(b,q+121,4),*d(b,q+154,4))
    if not all(math.isfinite(x) for x in v):return None
    v=tuple(map(F,v))
    o,n,m,t,s,xh,xl,yh,yl=v[:3],v[3:6],v[6:15],v[15:18],*v[18:]
    a=m[::3];b=m[1::3];c=m[2::3]
    if s!=1 or not xh>xl or not yh>yl or n!=c:return None
    if any(dot(x,y)!=int(i==j)for i,x in enumerate((a,b,c))for j,y in enumerate((a,b,c))):return None
    if not any(o) or t!=tuple(-dot(o,x)for x in (a,b,c)):return None
    return (o,n,m,t)
W=defaultdict(list)
E=defaultdict(list)
if original:
    for h,i,c,a,z,*_ in json.loads((D/'scope.json').read_bytes())['rows']:
        W[h,i].append((c,a,z))
    for r in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
        E[r[0],r[1]].append(r)
C=Counter();codes=Counter();files=set();out=[]
for ln in sys.stdin:
    h,c,ss=json.loads(ln)
    files.add(h)
    for i,name,src in ss:
        wins=W.pop((h,i),[])
        if original and not wins:continue
        C['checkedWindows']+=len(wins)
        codes[c]+=1
        b=b64decode(src)
        dg=sha256(b).hexdigest()
        for m in re.finditer(re.escape(T),b):
            p,q=m.span()
            C['literal']+=1
            v=signed_frame(b,q)
            if v is None:continue
            C['exactTransforms']+=1
            tail=q+217
            C['completeRightTail']+=tail+5<len(b) and 0x8000<=U2.unpack_from(b,tail)[0]<65535 and b[tail+4:tail+7]==bytes.fromhex('fffeff')
            Z=[(a,z)for c0,a,z in wins if c0==c and a<=p<q<z]
            C['originalGapCases']+=bool(Z)
            shifted=[signed_frame(b,q+k) is not None for k in (-4,-2,2,4)]
            C['shiftedWholeFrame']+=sum(shifted)
            anchors=[]
            if Z:
                a,z=Z[0]
                left=[r for r in E[h,i] if r[7]+12==a]
                right=[r for r in E[h,i] if r[2]==z]
                assert len(left)==len(right)==1 and z==tail+2
                anchors=[left[0][8],right[0][8]]
            out.append(dict(h=h,c=c,i=i,cfg=int(name.rsplit('-',2)[1]),p=p,q=q,rfDigest=dg,
                            tail=tail,gaps=Z,anchors=anchors,shiftedFrame=shifted))
assert not W
print(json.dumps(dict(files=len(files),codes=dict(codes),counts=dict(C),rows=sorted(out,key=lambda r:(r['h'],r['i'],r['q']))),sort_keys=True,separators=(',',':')))
