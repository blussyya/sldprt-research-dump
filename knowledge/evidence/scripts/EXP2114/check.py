"""Check nested same-stream component copies in projected-line envelopes."""
from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,lzma,re,struct,sys

S,D,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
original=mode=='original'
P=bytes.fromhex('ffff01001000')+b'moPLineProject_c'
DK=bytes.fromhex('7dc39425ad49b254')*2
N=struct.Struct('<4H2I')
W=defaultdict(list);E=defaultdict(set); prior=defaultdict(list)
scope=json.loads((D/'feature-scope.json').read_bytes())['rows']
if original:
    for r in scope:W[r[0],r[1]].append(r)
    for r in json.load(gzip.open(S/'EXP203/ranges.json.gz')):E[r[0],r[1]].add(r[2])
    for r in json.loads(lzma.decompress((S/'EXP266/ranges.json.xz').read_bytes())):prior[r[0],r[1]].append(r)
def width(c):
    return 43 if c<=10000 else 67 if c==11000 else 75 if c==12000 else 79 if c<17000 else 83
def short(t):return 0x8000<=t<65535
def u(b,p):return struct.unpack_from('<H',b,p)[0]
def key(b,p):
    if p<0 or p+16>len(b):return None
    x,y,z,d,a,s=N.unpack_from(b,p)
    if short(x)and not y and short(z)and 0<d<32767 and a and 700000000<=s<=2200000000:return a,s
def featureFence(b,p):
    return p>=0 and p+6<=len(b) and short(u(b,p))and b[p+2:p+5]==bytes.fromhex('fffeff') and b[p+5]>0
def body(q,b,w,tag=None):
    return (q>=4 and q+w<=len(b)and b[q:q+4]==bytes.fromhex('02000000')
            and short(u(b,q-4))and short(u(b,q-2)) and (tag is None or u(b,q-2)==tag)
            and (w<67 or b[q+43:q+59]==bytes([255])*16))
def legacy(b,q,w):
    assert q+w<=len(b)
    for m in re.finditer(re.escape(DK),b[:q]):
        p=m.start()-20
        a=p-3-w
        if p>=2 and a>=2 and p+38<=len(b) and (x:=key(b,p+38))and body(a,b,w):
            f,s,n=struct.unpack_from('<3I',b,p)
            if (f,s)in ((1,0),(0xffffffff,0xffffffff)) and 1<=n<=38 and u(b,p+36)==0:
                yield a,p+38
C=Counter();codes=Counter();R=[]; files=set()
for line in sys.stdin:
    h,c,ss=json.loads(line);files.add(h)
    for i,n,d in ss:
        matches=W.pop((h,i),[])
        if original and not matches:continue
        b=b64decode(d);codes[c]+=1
        C['windows']+=len(matches)
        w=width(c)
        originalSources=prior[h,i]
        for m in re.finditer(re.escape(P),b):
            p,q=m.span()
            C['literal']+=1
            target=[r for r in matches if r[3]<=p<q<=r[4]]
            if original and not target:continue
            if q+8>len(b)or b[q+2:q+6]!=bytes.fromhex('01000000'):continue
            n0=u(b,q+6)
            if not 0<n0<=16:continue
            pos=[q+8+(w+9)*j+4 for j in range(n0)]
            z=pos[-1]+w+15
            if not all(body(x,b,w)for x in pos)or not featureFence(b,z):continue
            if original:
                if not target or target[0][4]!=z or z not in E[h,i]:continue
                a=target[0][3];left=key(b,a-16)
                assert left
            else:
                a=None;left=None
            C['guardedLiteralEnvelopes']+=1
            digest=sha256(b).hexdigest()
            children=[]
            for x in pos:
                tag=u(b,x-2)
                if original:
                    peers=[]
                    for r in originalSources:
                        v=r[4]
                        if r[-2]!=tag or v>=p:continue
                        assert u(b,v-2)==tag
                        if b[v:v+w]==b[x:x+w]:
                            peers.append((v,r[8],r[-1]))
                else:
                    peers=[(v,z0,None) for v,z0 in legacy(b,x,w)
                            if u(b,v-2)==tag and b[v:v+w]==b[x:x+w]]
                matching=[(x0,z0,k)for x0,z0,k in peers if left and key(b,z0)==left]
                keys={key(b,z0)for _,z0,_ in peers}-{None}
                shifted=[sum(b[x+j:x+j+w]==b[v:v+w]for v,z0,k in peers) for j in (-4,-2,2,4)]
                C['children']+=1;C['completeEarlierComponentCopies']+=bool(peers)
                C['alternateEarlierNamePairs']+=len(keys)>1
                C['typedFaceCopyAndName']+=len(matching)==1 and matching[0][2]=='moCompFace_c'
                C['shiftedBodyCopy']+=sum(shifted)
                children.append([x,x+w,peers,matching,len(keys),shifted])
            R.append(dict(h=h,c=c,i=i,cfg=int(n.rsplit('-',2)[1]),a=a,z=z,p=p,q=q,rfDigest=digest,
                          children=children))
assert not W
print(json.dumps(dict(counts=dict(C),codes=dict(codes),files=len(files),rows=sorted(R,key=lambda r:(r['h'],r['i'],r['p']))),
                 sort_keys=True,separators=(',',':')))
