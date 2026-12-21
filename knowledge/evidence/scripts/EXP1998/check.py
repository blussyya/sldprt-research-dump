from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import base64,json,re,sys

s=Path(sys.argv[1]);mode=sys.argv[2];scope=Path(sys.argv[3])
double=bytes.fromhex("7dc39425ad49b254")*2
footer={bytes(12):"zero12",bytes(16):"zero16",
        bytes(8)+bytes.fromhex("0000803e")+bytes(12):"coded24_3e80",
        bytes(8)+bytes.fromhex("0000983a")+bytes(12):"coded24_3a98"}
guid_pat=re.compile(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}")
def guid(b,p):
    if p<0 or p+76>len(b) or b[p:p+4]!=bytes.fromhex("fffeff24"):
        return None
    q=b[p+4:p+76].decode("utf-16le",errors="replace")
    return sha256(q.encode()).hexdigest() if guid_pat.fullmatch(q) else None
def prefix(b,a):
    if a<40 or a>len(b) or b[a-18:a]!=double+bytes(2):
        return None
    l,r,n,flag=unpack_from("<4I",b,a-38)
    if (l,r) not in {(1,0),(0xffffffff,0xffffffff)} or not 2<=n<=128 or flag!=0x200:
        return None
    return n
def decode(b,a,n):
    p=a; seen=[];prev=0
    for _ in range(n-1):
        if p+2>len(b):return None
        x=unpack_from("<H",b,p)[0];width=2
        if x==0x7fff:
            if p+6>len(b):return None
            x=unpack_from("<I",b,p+2)[0];width=6
            if not 0x7fff<=x<0x80000000:return None
        elif not 0<x<0x7fff:
            return None
        if x<=prev:return None
        seen.append((p,p+width,x,width))
        prev=x;p+=width
    return seen,p

W=defaultdict(list)
if mode=="original":
    for h,i,c,a,z,*_ in json.loads(scope.read_bytes())["rows"]:
        W[h,i].append((c,a,z))
    assert sum(map(len,W.values()))==811
proof=[];refused=[];counts=Counter();by=Counter();scope_keys=set();inputs=set()
for line in sys.stdin:
    h,c,streams=json.loads(line)
    assert h not in inputs
    inputs.add(h)
    for i,name,text in streams:
        b=base64.b64decode(text)
        assert name.endswith("-ResolvedFeatures")
        if mode=="original":
            rows=sorted(W.pop((h,i),[]))
        else:
            rows=[]
            for m in re.finditer(re.escape(double+bytes(2)),b):
                a=m.end();n=prefix(b,a)
                if n is None:continue
                counts["prefixGuard"]+=1
                q=decode(b,a,n)
                if q is None:continue
                end=q[1]
                for suffix in footer:
                    z=end+len(suffix)
                    if b.startswith(suffix,end) and guid(b,z):
                        rows.append((c,a,z))
        for code,a,z in rows:
            assert code==c and guid(b,z)
            counts["guidFences"]+=1
            n=prefix(b,a)
            q=decode(b,a,n) if n else None
            if not q or q[1]>z or b[q[1]:z] not in footer:
                refused.append([h,i,c,a,z,n,bool(q)])
                continue
            fields,end=q
            assert len(fields)==n-1
            scope_keys.add((h,i));counts["counted"]+=1
            short=sum(w==2 for _,_,_,w in fields)
            long=len(fields)-short
            counts.update(short=short,long=long)
            counts["targetFirstRefShiftMatch"]+=sum(bool(decode(b,a+j,n) and decode(b,a+j,n)[1]==end) for j in (-4,-2,2,4))
            counts["shiftedPrefixMatch"]+=sum(bool(prefix(b,a+j))for j in (-4,-2,2,4))
            counts["shiftedGuidMatch"]+=sum(bool(guid(b,z+j))for j in (-4,-2,2,4))
            counts["wrongCountSameEnd"]+=sum(bool(decode(b,a,n+j) and decode(b,a,n+j)[1]==end) for j in (-2,-1,1,2)if n+j>=2)
            k=footer[b[end:z]]
            by[(c,k,short,long)]+=1
            proof.append([h,i,c,a,z,n,end,k,short,long,sha256(b[a-2:end]).hexdigest(),guid(b,z)])
assert not W
print(json.dumps(dict(counts=counts,inputFiles=len(inputs),scopeFiles=len({h for h,_ in scope_keys}),
    scopeStreams=len(scope_keys),by=[[list(k),v]for k,v in sorted(by.items())],rows=sorted(proof),
    refused=sorted(refused)),sort_keys=True,separators=(",",":")))
