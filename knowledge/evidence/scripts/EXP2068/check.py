"""Read literal thin and end declarations at checked RF parameter releases."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import base64, json, lzma, re, struct, sys

S,D,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
original=mode=='original'
def record(text):
    b=text.encode()
    return struct.pack('<3H',65535,1,len(b))+b

T=record('moThinSpec_c')
E=record('moFromEndSpec_c')
M=bytes.fromhex('ffff0000')
F=bytes.fromhex('ffffffff00000000000080bf')
empty=bytes.fromhex('fffeff00')
R={}
for r in json.loads(lzma.decompress((S/'EXP1220'/f'{mode}-release-prefixes.json.xz').read_bytes()))['rows']:
    R[r['file'],r['stream'],r['a']]=r['release']
W=defaultdict(list)
if original:
    for r in json.loads((D/'scope.json').read_bytes())['rows']:
        W[r[0],r[1]].append(r)

def guard(b,p,literal=True):
    q=p+len(T)
    if p<0 or q+53>len(b) or (literal and not b.startswith(T,p)):return
    lead=struct.unpack_from('<H',b,q)[0]
    if not 0x8000<=lead<65535 or b[q+2:q+18]!=bytes(16):return
    if b[q+18:q+22]!=M or b[q+22] not in (1,3) or b[q+23:q+35]!=F:return
    if b[q+35:q+39]!=bytes(4) or b[q+43:q+49]!=bytes(6):return
    return q+49,b[q+22]

C=Counter(); hits=[];allcodes=Counter(); files=set()
for line in sys.stdin:
    h,c,streams=json.loads(line)
    files.add(h)
    for i,name,data in streams:
        b=base64.b64decode(data)
        if original and (h,i) not in W:continue
        allcodes[c]+=1
        windows=W.pop((h,i),[])
        for r in windows:
            a,z=r[3:5]
            assert r[2]==c and r[-1]==len(b) and b[a-4:a]==empty
            C['boundedWindows']+=1
        digest=sha256(b).hexdigest()
        for m in re.finditer(re.escape(T),b):
            p=m.start()
            C['literalThin']+=1
            C['literalCode'+str(c)]+=1
            g=guard(b,p)
            if g is None:continue
            z,modeword=g
            if not 0<struct.unpack_from('<I',b,z)[0]<=c:continue
            C['completeGuard']+=1
            a=[r[3]for r in windows if r[4]==z and r[3]<=p]
            C['inBoundedWindow']+=bool(a)
            shifted=sum(guard(b,p+d,False) is not None for d in (-4,-2,2,4))
            C['shiftedGuard']+=shifted
            anchored=R.get((h[:8],i,z)) == struct.unpack_from('<I',b,z)[0]
            C['independentReleaseAnchor']+=anchored
            endAt=p-53
            older=b.startswith(E,endAt) and bool(a) and a[0]<=endAt
            C['previousEndSpecAtMinus53']+=older
            endAlt=0
            if older:
                payload=b[endAt+len(E):p]
                endAlt=sum(b[k.end():k.end()+len(payload)]==payload
                           for k in re.finditer(re.escape(E),b[:endAt]))
            C['earlierExactEndBody']+=endAlt
            hits.append(dict(h=h,c=c,i=i,cfg=int(name.rsplit('-',2)[1]),p=p,q=p+len(T),releaseAt=z,
                             footerShape=modeword,independentReleaseAnchor=anchored,outer=a,endSpec=endAt if older else None,
                             earlierEndBodyCopies=endAlt,rfDigest=digest))
assert not W
print(json.dumps(dict(files=len(files),scopeByCode=dict(sorted(allcodes.items())),counts=dict(C),
                      rows=sorted(hits,key=lambda r:(r['h'],r['i'],r['p']))),sort_keys=True,separators=(',',':')))
