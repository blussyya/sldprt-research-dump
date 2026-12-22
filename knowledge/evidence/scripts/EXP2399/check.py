"""Derive packed-list lengths without consulting the stored candidate counts."""
import base64,json,struct,re,sys,lzma,math
from hashlib import sha256
from pathlib import Path
from collections import Counter,defaultdict

S,R,M=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(S/x) for x in ('EXP1160','EXP1220','EXP268')]
from topology_naming_rows import naming
from check_legacy_release_prefixes import history_versions
load=lambda p:json.loads(p.read_bytes())
rank=R.read_bytes()
assert sha256(rank).hexdigest()==load(S/'EXP2371/ledger.json')['rankSHA256']
K=['copiedNamingLink.savedSecond','parameterRelease.savedRelease']
A=[q for q in json.loads(rank)['rows'] if q[5:7]==K and q[-1]=='Config-N-ResolvedFeatures']
assert len(A)==114 and sum(q[4]-q[3] for q in A)==40001
ref={tuple(q) for q in load(S/'EXP1930/scope.json')['rows']}
assert {(h,c,i,a,z) for h,i,c,a,z,*_ in A}==ref
orig_files=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
W=defaultdict(list)
for h,i,c,a,z,_,_,n,_ in A:W[h,i].append((c,a,z,n,None))
if M.startswith('net'):
    W.clear()
    for h,i,c,sc,a,z,x,y,digest,r,*_ in load(S/'EXP1908/net-proof.json')['rows']:
        assert h not in orig_files
        W[h,i].append((c,a,z,None,[x,y,digest,r]))
    assert sum(map(len,W.values()))==420
if M.endswith('scope'):
    print(json.dumps(dict(rows=[[h]for h in sorted({h for h,i in W})])));raise SystemExit
original=M=='original'
F=bytes.fromhex('7dc39425ad49b254')*2
U=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json'),
              (2345,'extractedDelta','ledger.json'),(2351,'extractedDelta','ledger.json'),
              (2355,'extractedDelta','ledger.json'),(2361,'extractedDelta','ledger.json'),
              (2363,'extractedDelta','ledger.json'),(2371,'extractedDelta','ledger.json')):
    for h,i,j,rr in load(S/f'EXP{n}'/f)[k]:
        assert j is None
        U[h,i].extend((a,z) for a,z,*_ in rr)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,z,*_ in load(S/f'EXP{n}'/'proposal.json'):
        U[h,i].append((a,z))
def h16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def short(n):return 0x8000<=n<65535
def pre(b,p):
    return (p>=0 and p+38<=len(b) and short(h16(b,p)) and
            (u32(b,p+2),u32(b,p+6),u32(b,p+15))==(1,0,3) and b[p+22:p+38]==F)
def tuple_head(b,x):
    if x<8 or x+32>len(b) or not (h16(b,x-8)==1 and short(h16(b,x-6)) and u32(b,x-4)==1):return False
    v=struct.unpack_from('<4d',b,x)
    return all(math.isfinite(k) and abs(k)<10 for k in v) and 1e-8<v[-1]<10
def lengths(b,start,next0,trailer):
    out=[]
    for bridge in (0,2,4):
        end=next0-trailer-bridge
        n,r=divmod(end-start,2)
        if r or not 2<=n<=40 or any(b[end:next0]):continue
        vals=struct.unpack_from(f'<{n}H',b,start)
        nz=[k for k in vals if k]
        if vals[0] or len(nz)<2 or nz!=sorted(set(nz)) or nz[-1]>=32768:continue
        out.append((n,nz[0],nz[-1]))
    return out

def variants(b,a,z):
    found=[]
    markers=[a+m.start()-22 for m in re.finditer(re.escape(F),b[a:z]) if pre(b,a+m.start()-22)]
    for ix,p in enumerate(markers):
        x=p-68
        if x-8<a or not tuple_head(b,x):continue
        key=b[x-8:x+32]
        for t in re.finditer(re.escape(key),b[p+38:z]):
            y=p+46+t.start()
            if not tuple_head(b,y):continue
            for q in markers[ix+1:]:
                if q>=y-20 or h16(b,q)!=h16(b,p):continue
                A0=lengths(b,p+38,q,10)
                # The last eight bytes before y are the duplicate numeric-frame lead.
                B0=lengths(b,q+38,y-8,12)
                v=[(n,m) for n,_,hi in A0 for m,lo,_ in B0 if lo>hi]
                if v:found.append((p,q,x,y,v))
    return found

C=Counter(); records=[]; proposal=[]; rejected=[]
for h,c,rows in map(json.loads,sys.stdin):
    hist=set().union(*(history_versions(base64.b64decode(x)) for _,n,x in rows if n.rsplit('/',1)[-1]=='History'))
    for i,n,x in rows:
        meta=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        if not meta:continue
        Q=W.pop((h,i),[])
        if not Q:continue
        b=base64.b64decode(x); digest=sha256(b).hexdigest()
        for cc,a,z,sz,seed in Q:
            assert cc==c and (sz is None or sz==len(b))
            if seed:assert seed[2]==digest
            C['windows']+=1
            left=naming(b,a-16)
            strictLeft=bool(left and 0<left[-2]<65536 and 700000000<=left[-1]<=2200000000)
            if original:
                if not strictLeft:
                    C['leftRejected']+=1
                    rejected.append(dict(h=h,i=i,c=c,a=a,z=z,rfDigest=digest,reason='leftRejected'));continue
                C['typedLeft']+=1
            elif strictLeft:
                C['netStrictLeft']+=1
            release,zero,flag=struct.unpack_from('<III',b,z)
            ident=dict(h=h,i=i,c=c,cfg=int(meta[1]),a=a,z=z,rfDigest=digest)
            if not (release in hist and 0<release<=c and zero==0 and flag in (0,128,524416) and b[z+12:z+48]==bytes(36)):
                C['rightReleaseRejected']+=1
                rejected.append(dict(**ident,reason='rightReleaseRejected'));continue
            if seed:assert release==seed[3]
            C['rightRelease']+=1
            v=variants(b,a,z)
            if seed:v=[r for r in v if r[2:4]==tuple(seed[:2])]
            if len(v)!=1:
                C['noUniqueCountBlindFrame']+=1
                rejected.append(dict(**ident,reason='noUniqueCountBlindFrame',candidates=v));continue
            p,q,x,y,V=v[0]
            C['uniqueCountBlindFrame']+=1
            got=(u32(b,p+10),u32(b,q+10))
            if got not in V:
                C['rawCountsDisagree']+=1
                rejected.append(dict(**ident,reason='rawCountsDisagree',candidates=v,stored=got));continue
            options=[sorted({r[j]for r in V}) for j in (0,1)]
            stable=[len(U0)==1 for U0 in options]
            shifted=[[u32(b,t+10+d) in opt for d in (-4,-2,2,4)]for t,opt in zip((p,q),options)]
            C['netStrictLeftUniqueBoth']+=bool(not original and strictLeft and all(stable))
            C['uniqueBoth']+=all(stable)
            C['uniqueBothEarlierRelease']+=all(stable) and release<c
            C['eitherUnique']+=any(stable)
            C['exactIndividual']+=sum(stable)
            C['anyPhaseCollision']+=any(any(s) for s in shifted)
            for j,t in enumerate((p,q)):
                if not stable[j] or any(shifted[j]):continue
                C['usableIndependentCounts']+=1
                if original:
                    off=t+10
                    assert all(off+4<=x0 or y0<=off for x0,y0 in U[h,i])
                    proposal.append([h,i,off,off+4,'pairedReleaseList.elementCountLE32','outside',a,z,*K,digest])
            records.append(dict(h=h,i=i,c=c,cfg=int(meta[1]),a=a,z=z,p=p,q=q,x=x,y=y,release=release,
                                inferredLengths=options,eligiblePairs=V,stored=got,shifted=shifted,strictLeft=strictLeft,rfDigest=digest))
assert not W
print(json.dumps(dict(mode=M,counts=C,rows=sorted(records,key=lambda r:(r['h'],r['i'],r['a'])),rejects=sorted(rejected,key=lambda r:(r['h'],r['i'],r['a'])),proposal=sorted(proposal)),sort_keys=True,separators=(',',':')))
