import base64,gzip,json,lzma,math,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,R=map(Path,sys.argv[1:3]); mode=sys.argv[3]
load=lambda p:json.loads(p.read_bytes())
rank=R.read_bytes()
assert sha256(rank).hexdigest()==load(S/'EXP2317/ledger.json')['rankSHA256']
L='copiedNamingLink.savedSecond';T='topologyReference.shortTag'
W=[q for q in json.loads(rank)['rows'] if q[5:7]==[L,T] and q[8]=='Config-N-ResolvedFeatures']
assert len(W)==1297 and sum(r[4]-r[3] for r in W)==34869
if mode=='scope':
    print(json.dumps(dict(rows=[r for r in W if r[4]-r[3]==86])));sys.exit()
G=defaultdict(list)
for h,i,c,a,z,l,t,N,K in W:
    if z-a==86:G[h,i].append((c,a,z,N))
old=defaultdict(list)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in load(S/f'EXP{n}/proposal.json'):old[h[:8],i].append((a,z))
for n,f,k in ((2181,'delta-and-ledger','delta'),(2283,'ledger','extractedDelta'),
              (2289,'ledger','extractedDelta'),(2297,'ledger','extractedDelta'),(2317,'ledger','extractedDelta')):
    for h,i,j,ww in load(S/f'EXP{n}/{f}.json')[k]:
        assert j is None
        old[h[:8],i].extend((a,z) for a,z,*_ in ww)
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
I={(h,i,c,a,q,e,f) for h,i,c,k,a,q,e,f,*_ in json.load(gzip.open(S/'EXP249/ranges.json.gz')) if k=='declared'}
D=(-4,-2,2,4)
U=lambda b,p:struct.unpack_from('<I',b,p)[0]
H=lambda b,p:struct.unpack_from('<H',b,p)[0]
short=lambda t:0x8000<=t<0xffff
K=struct.pack('<2d',1e100,1e100)
Mark=b'\xff\xff\x01\x00\x12\x00moBBoxCenterData_c'

def identity(b,p):
    if p<0 or p+16>len(b) or not(short(H(b,p)) and short(H(b,p+4))) or H(b,p+2) or H(b,p+6)>=32767:
        return
    k,t=struct.unpack_from('<2I',b,p+8)
    if 0<k<65536 and 700000000<=t<=2200000000:return k,t

def prefix(b,z):
    if z<0 or z+40>len(b) or not short(H(b,z)):return False
    u,v,n=struct.unpack_from('<3I',b,z+2)
    return (u,v) in ((1,0),(0xffffffff,0xffffffff)) and 1<=n<=4096 and b[z+22:z+38]==K and H(b,z+38)==0

def regular(b,p):
    q=struct.unpack_from('<4d',b,p)
    return all(math.isfinite(x) and abs(x)<10 for x in q) and q[3]>1e-8 and max(map(abs,q[:3]))>1e-12

def literal(b):
    for m in re.finditer(re.escape(Mark),b):
        q=m.end()
        if q+50>len(b) or U(b,q)!=1 or not regular(b,q+4):continue
        n=H(b,q+44);e=q+46+4*n
        if n<=1024 and e+6<=len(b) and H(b,e+4) not in (0x7fff,0xffff):
            yield m.start(),q,q+4,n,e,e+4

def box(b,a,z):
    p=a+24
    if z-a!=86 or a<0 or z>len(b) or H(b,p-8)!=1 or not short(H(b,p-6)):return False
    return U(b,p-4)==1 and U(b,p+32)==1 and regular(b,p)

counts=Counter();out=[]
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    streams={}
    for i,n,raw in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        if m:streams[i]=(int(m[1]),base64.b64decode(raw,validate=True))
    for i,(cfg,b) in streams.items():
        rows=G.pop((h,i),[]) if mode=='original' else []
        if mode=='net':
            for m in re.finditer(re.escape(K),b):
                z=m.start()-22;a=z-86
                if a>=16 and box(b,a,z) and identity(b,a-16) and prefix(b,z):
                    rows.append((c,a,z,len(b)))
        if not rows:continue
        sources=list(literal(b));digest=sha256(b).hexdigest()
        others=[(j,q,list(literal(q))) for j,(cf,q) in streams.items() if cf!=cfg]
        for c0,a,z,n in rows:
            counts['scope']+=1
            assert c==c0 and len(b)==n
            if not identity(b,a-16) or not prefix(b,z):
                counts['anchorRefusal']+=1
                continue
            if not box(b,a,z):
                counts['shapeRefusal']+=1
                continue
            x=a+24;v=b[x:x+32]
            counts['boxShape']+=1
            following=identity(b,z+40)
            src=[p for p in sources if p[4]<=a or p[0]>=z]
            exact=[p for p in src if b[p[2]:p[2]+32]==v]
            typed=[p for p in exact if (h,i,c,p[0],p[1],p[4],p[5]) in I]
            shifts=[sum(b[x+d:x+d+32]==b[p[2]:p[2]+32] or b[p[2]+d:p[2]+d+32]==v for p in src) for d in D]
            wrong=[sum(q[y:y+32]==v for _,_,y,_,_,_ in ss0) for _,q,ss0 in others]
            rightShifts=sum(prefix(b,z+d) for d in D)
            leftShifts=sum(bool(identity(b,a-16+d)) for d in D)
            reverse=v[16:24]+v[8:16]+v[0:8]+v[24:32]
            reversedHits=sum(b[p[2]:p[2]+32]==reverse for p in src)
            included=(len(exact)==1 and (mode=='net' or len(typed)==1) and not any(shifts)
                      and not rightShifts and not leftShifts and not reversedHits)
            overlap=any(x<t and q<x+32 for q,t in old[h[:8],i])
            counts['literalAvailable']+=bool(src)
            counts['literalMatch']+=bool(exact)
            counts['matchInDifferentConfigOnly']+=bool(any(wrong) and not exact)
            counts['differentConfigComparable']+=any(ss0 for _,_,ss0 in others)
            counts['positive']+=included and not overlap
            out.append([h,i,c,cfg,a,z,x,digest,len(src),exact,typed,shifts,rightShifts,leftShifts,
                        bool(following),wrong,included,overlap,reversedHits,[(j,len(lit)) for j,_,lit in others]])
if mode=='original':
    assert not G and counts['scope']==41
print(json.dumps(dict(counts=counts,rows=sorted(out)),sort_keys=True,separators=(',',':')))
