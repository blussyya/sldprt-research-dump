"""Check short-reference box tuples against a typed literal copy."""
import base64,hashlib,json,lzma,math,re,struct,sys,zlib
from pathlib import Path
from collections import Counter,defaultdict
S=Path(sys.argv[1])
mode=sys.argv[2]
sys.path[:0]=[str(S/'EXP567'),str(S/'EXP268'),str(S/'EXP1220')]
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
from check_legacy_release_prefixes import history_versions
SHORT=lambda n:0x8000<=n<65535
U=lambda b,p:struct.unpack_from('<I',b,p)[0]
H=lambda b,p:struct.unpack_from('<H',b,p)[0]
BOX=b'\xff\xff\x01\x00\x12\x00moBBoxCenterData_c'
C=Counter()
def plausible(b,p):
    v=struct.unpack_from('<4d',b,p)
    return all(math.isfinite(x) and abs(x)<10 for x in v)and v[3]>1e-8 and max(abs(x) for x in v[:3])>1e-12
def literal(b):
    for m in re.finditer(re.escape(BOX),b):
        a=m.end()
        if a+50>len(b)or U(b,a)!=1 or not plausible(b,a+4):continue
        n=H(b,a+44); z=a+46+4*n
        if n>1024 or z+6>len(b) or H(b,z+4) in (0x7fff,0xffff):continue
        yield (a+4,m.start(),n,z)
def extract(raw,spans,i,size):
    chunks=[]
    for a,z,k,*rest in spans:
        if not rest or rest[0]!=i:continue
        if k=='deflate':chunks.append((0,zlib.decompress(raw[a:z],-15)))
        elif k in ('stream','miniStream'):chunks.append((rest[1],raw[a:z]))
    b=bytearray()
    for p,x in sorted(chunks):
        assert len(b)==p
        b.extend(x)
    assert len(b)==size
    return bytes(b)
def frame(b,c,p,z):
    a=p-16
    if a<16 or z+39>len(b) or z-p not in (78,84):return False
    n=naming(b,a-16)
    if n is None or not(0<n[-2]<65536 and 700000000<=n[-1]<=2200000000):return False
    if b[a+4:p]!=bytes(12) or U(b,p)!=c or b[p+4:p+10]!=bytes.fromhex('000000000100'):return False
    if not SHORT(H(b,p+10)) or U(b,p+12)!=1 or U(b,p+48)!=1:return False
    if b[p+56:p+62]!=bytes(6) or not plausible(b,p+16):return False
    return prefix(b,z+2) is not None
def check(h,i,c,b,history,wins=None):
    ls=list(literal(b))
    ranges=[]
    if wins is None:
        lead=struct.pack('<I',c)+bytes.fromhex('000000000100')
        for m in re.finditer(re.escape(lead),b):
            p=m.start()
            for n in (78,84):
                if frame(b,c,p,p+n):ranges.append((p-16,p+n))
    else:
        ranges=sorted({(a,z)for a,z in wins if frame(b,c,a+16,z)})
    for a,z in ranges:
        p=a+16;q=p+16
        assert c in history
        exact=[row for row in ls if b[row[0]:row[0]+32]==b[q:q+32]]
        dimShift=sum(b[q+k:q+k+32]==b[l:l+32] for k in (-4,-2,2,4) for l,*_ in exact)
        C['guarded']+=1
        C['knownLiteralInSameStream']+=bool(ls)
        C['exact']+=bool(exact)
        C['shifted']+=dimShift
        C['releaseShifted']+=sum(frame(b,c,p+j,z+j)for j in (-4,-2,2,4))
        R.append(dict(h=h,stream=i,code=c,start=a,end=z,release=p,tuple=q,sources=exact,shifted=dimShift))
R=[]
if mode=='original':
    root=Path(sys.argv[3]);scope=Path(sys.argv[4]);W=defaultdict(lambda:defaultdict(list))
    g,=json.load(scope.open())
    for h,i,c,a,z in g['rows']:W[h][i].append((a,z))
    A=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
    for f in root.rglob('*'):
        if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
        raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
        mm=W.pop(h,None)
        if not mm:continue
        c,_,_,slots,tab=A[h]
        ii=[j for j,ss in enumerate(tab) if ss[0]=='History']
        if len(ii)!=1:continue
        j,=ii
        hs=history_versions(extract(raw,slots,j,tab[j][1]))
        for i,w in mm.items():
            assert tab[i][0]=='Config-N-ResolvedFeatures'
            check(h,i,c,extract(raw,slots,i,tab[i][1]),hs,w)
    assert not W
else:
    for line in sys.stdin:
        h,i,c,b,hs=json.loads(line)
        check(h,i,c,base64.b64decode(b),hs)
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda r:(r['h'],r['stream'],r['tuple']))),sort_keys=True,separators=(',',':')))
