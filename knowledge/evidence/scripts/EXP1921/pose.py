from collections import Counter,defaultdict
from hashlib import sha256
import base64,json,math,struct,sys
mode=sys.argv[1]
want=defaultdict(list)
for h,c,i,a,z in json.load(open(sys.argv[2]))['rows']:
    want[h,i].append((c,a,z))
L=struct.pack('<4d',-1,1,1,-1)
S=struct.pack('<3i',-12345,-12345,-12345)
C=Counter()
out=[]
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def high(n):return 0x8000<=n<65535
def left(b,a):
    if a<16:return None
    x,ctx,y,doc,feature,stamp=struct.unpack_from('<4H2I',b,a-16)
    if high(x) and ctx==0 and high(y) and 0<doc<32768 and 0<feature<100000 and 600000000<=stamp<=2300000000:
        return feature,stamp
def right(b,z):
    if not (z>=2 and z+6<len(b) and high(u16(b,z-2)) and high(u16(b,z)) and b[z+2:z+5]==b'\xff\xfe\xff'):
        return False
    n=b[z+5]
    if not (0<n<255 and z+6+2*n<=len(b)):return False
    try:
        t=b[z+6:z+6+2*n].decode('utf-16le')
    except UnicodeDecodeError:return False
    return all(x.isprintable() for x in t)
def pose(b,p):
    if b[p-32:p]!=L:return False
    v=struct.unpack_from('<6d',b,p)
    return all(math.isfinite(x) and abs(x)<100 for x in v) and math.hypot(*v[:3])>1e-8 and abs(math.hypot(*v[3:])-1)<1e-12
for line in sys.stdin:
    h,c,stream_rows=json.loads(line)
    for i,n,x in stream_rows:
        if not n.endswith('-ResolvedFeatures'):continue
        b=base64.b64decode(x);digest=sha256(b).hexdigest()
        if mode=='original':scopes=want.pop((h,i),[])
        else:
            scopes=[]; v0=-1
            while (v0:=b.find(L,v0+1))>=0:
                a=v0-88;z=a+348
                if a>=16 and z<len(b) and b[a+52:a+64]==S:scopes.append((c,a,z))
        for code,a,z in scopes:
            C['gaps']+=1
            assert c==code
            if z-a!=348:continue
            C['exactWidth']+=1
            p=a+120
            l=left(b,a)
            if not(l and right(b,z) and b[a+52:a+64]==S and pose(b,p)):
                C['guardRefused']+=1
                continue
            shifts=[d for d in (-4,-2,2,4) if pose(b,p+d)]
            rshifts=[d for d in (-4,-2,2,4) if right(b,z+d)]
            if shifts or rshifts:
                C['shiftedGuard']+=1
                continue
            f,t=l
            C['framed']+=1
            out.append(dict(file=h,stream=i,code=c,gap=[a,z],poseAt=p,feature=f,stamp=t,rfSHA256=digest))
assert mode=='net' or not want
print(json.dumps(dict(counts=C,rows=sorted(out,key=lambda q:(q['file'],q['stream'],q['poseAt']))),sort_keys=True,separators=(',',':')))
