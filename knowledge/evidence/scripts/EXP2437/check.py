from collections import Counter,defaultdict
from base64 import b64decode
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
import json,lzma,re,sys,zlib

S=Path(sys.argv[1]);sys.path[:0]=[str(S/f'EXP{k}')for k in (567,268,266,1220)]
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
from short_reference_prefixes import KEY,component,body_width
from check_legacy_release_prefixes import history_versions

load=lambda p:json.loads(p.read_bytes())
H=lambda b:sha256(b).hexdigest()
D={q['h']:q for q in load(S/'EXP1682/proof.json')['streams']}
U=defaultdict(list)
for n in (1682,2110):
    f=S/f'EXP{n}'/'delta.json'
    V=json.load(lzma.open(f.with_suffix('.json.xz'))) if n==1682 else load(f)
    for h,i,j,rr in V:
        U[h[:8],i,j].extend((a,z) for a,z,*_ in rr)
T=load(S/'EXP2430/original.json')
for r in T['original']+[T['createdPair']]:
    U[r['h'][:8],r['i'],r['j']].append((r['a'],r['z']))
assert load(S/'EXP2431/ledger.json')['through']==2431
sh=(-4,-2,2,4)
F=re.compile(re.escape(KEY))
C=Counter();out=[]
def name(b,p):
    if p<0:return
    r=naming(b,p)
    if r and 0<r[2]<65536 and 700000000<=r[3]<=2200000000:return r
def topology(b,p,w):
    if not prefix(b,p+2):return
    n=name(b,p+40)
    if not n:return
    q=component(b,p+2,w)
    spans=[(p,p+40,'prefix'),(p,p+56,'namedPrefix')]
    if q and 0<=q-2<p and p+56-q+2>=56:
        spans.append((q-2,p+56,'componentReference'))
    return spans

for h,c,rows in map(json.loads,sys.stdin):
    d=D.pop(h)
    streams={n:(i,b64decode(x,validate=True)) for i,n,x in rows}
    i,raw=next((i,b) for n,(i,b) in streams.items() if n.rsplit('/',1)[-1]=='VisualStates__ZLB')
    assert i==d['i'] and H(raw)==d['streamHash']
    a,z=d['compressed'];x=zlib.decompressobj();b=x.decompress(raw[a:z],d['expanded']+1)
    assert x.eof and not(x.unconsumed_tail or x.unused_data) and H(b)==d['expandedHash'] and raw[z:]==bytes(8)
    gaps=[]
    for a,z,*_,digest in d['gaps']:
        assert H(b[a:z])==digest
        cur=a
        for p,q in sorted(U[h[:8],i,d['j']]):
            if p>=z or q<=cur:continue
            if p>cur:gaps.append((cur,p))
            cur=max(cur,q)
        if cur<z:gaps.append((cur,z))
    C['visualOutside']+=sum(z-a for a,z in gaps)
    if h.startswith('e1f38af5'):assert (2060,2076) in gaps
    active=[(a,z)for a,z in gaps if z-a>=24]
    C['targetBytes']+=sum(z-a for a,z in active)
    C['targetGaps']+=len(active)
    meta=set()
    for n,(j,v) in streams.items():
        if n.rsplit('/',1)[-1]=='History':meta.update(history_versions(v))
    W=defaultdict(list)
    inv=Counter()
    for n,(j,v) in streams.items():
        label=n.rsplit('/',1)[-1]
        if not re.fullmatch(r'(?:Config-\d+(?:-ResolvedFeatures)?|CMgr(?:Hdr2)?)',label,re.I):continue
        C['sameFileSourceStreams']+=1
        category='RF' if label.endswith('-ResolvedFeatures') else 'Config' if label.startswith('Config-') else 'Manager'
        for m in F.finditer(v):
            p=m.start()-22
            for x,y,role in topology(v,p,body_width(c)) or ():
                if any(v[x+s:y+s]==v[x:y] for s in sh):continue
                inv[category+'_'+role]+=1
                W[v[x:y]].append([j,x,y,role,H(v)])
    for a,z in active:
        hits=[]
        for token,src in W.items():
            if len(token)>z-a:continue
            for m in re.finditer(b'(?='+re.escape(token)+b')',b[a:z]):
                p=a+m.start()
                shift=sum(b[p+s:p+len(token)+s]==token for s in sh if a<=p+s and p+len(token)+s<=z)
                hits.append([p,p+len(token),src,shift])
        embedded=[p for p in range(a,z-39) if prefix(b,p+2)]
        # A release word is only a candidate when it has its full EXP1220 fixed prefix.
        release=[p for p in range(a,z-47) if
                 (q:=unpack_from('<3I',b,p))[0] in meta and 0<q[0]<=c and
                 q[1]==0 and q[2] in (0,128,524416) and b[p+12:p+48]==bytes(36)]
        C['completeTopologyCopies']+=len(hits)
        C['embeddedTopologyPrefixes']+=len(embedded)
        C['releasePrefixCandidates']+=len(release)
        out.append(dict(h=h,i=i,j=d['j'],c=c,a=a,z=z,digest=d['expandedHash'],sourceComparators=inv,
                        fits=hits,embedded=embedded,releasePrefixCandidates=release))
assert not D and C['visualOutside']==319
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(',',':')))
