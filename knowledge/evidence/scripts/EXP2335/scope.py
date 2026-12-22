import base64,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,R=map(Path,sys.argv[1:3]);mode=sys.argv[3]
rank=R.read_bytes()
load=lambda p:json.loads(p.read_bytes())
assert sha256(rank).hexdigest()==load(S/'EXP2317/ledger.json')['rankSHA256']
L,T='copiedNamingLink.savedSecond','topologyComponent.innerTag'
W=[r for r in json.loads(rank)['rows'] if r[5:7]==[L,T] and r[8]=='Config-N-ResolvedFeatures']
assert len(W)==426 and sum(r[4]-r[3] for r in W)==34215
widths=(18,22,26)
W=[r for r in W if r[4]-r[3] in widths];assert len(W)==225
if mode=='scope':
    print(json.dumps(dict(rows=W)));sys.exit()
sys.path[:0]=[str(S/f'EXP{x}') for x in (266,567,268)]
from short_reference_prefixes import body_width,component,KEY,short
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming

old=defaultdict(list)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2325):
    for h,i,a,z,*_ in load(S/f'EXP{n}/proposal.json'):old[h[:8],i].append((a,z))
for n,f,k in ((2181,'delta-and-ledger','delta'),(2283,'ledger','extractedDelta'),
              (2289,'ledger','extractedDelta'),(2297,'ledger','extractedDelta'),(2317,'ledger','extractedDelta')):
    for h,i,j,ww in load(S/f'EXP{n}/{f}.json')[k]:
        assert j is None
        old[h[:8],i].extend((a,z) for a,z,*_ in ww)
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
G=defaultdict(list)
for h,i,c,a,z,l,t,size,k in W:G[h,i].append((c,a,z,size))
counts=Counter();raw=[]
D=(-4,-2,2,4)
H=lambda b,x:struct.unpack_from('<H',b,x)[0]
U=lambda b,x:struct.unpack_from('<I',b,x)[0]
def left(b,a):
    if a<16 or a>len(b):return
    m=naming(b,a-16)
    if m and 0<m[2]<65536 and 700000000<=m[3]<=2200000000:return m

def right(b,z,w):
    q=z+2+w+3
    if z<2 or q+54>len(b) or not short(H(b,z-2)):return
    if not prefix(b,q) or component(b,q,w)!=z+2:return
    x,y=struct.unpack_from('<2I',b,z+9)
    if 0<x<65536 and x==y:return q,x

for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    for i,n,v in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        assert m
        g=G.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not g:continue
        cfg=int(m[1]);b=base64.b64decode(v,validate=True);x=body_width(c)
        if mode=='net':
            for hit in re.finditer(re.escape(KEY),b):
                z=hit.start()-20-2-x-3
                if not right(b,z,x):continue
                xx=[z-w for w in widths if left(b,z-w)]
                if len(xx)==1:g.append((c,xx[0],z,len(b)))
                elif xx:counts['ambiguousNetWidth']+=1
        for code,a,z,size in g:
            counts['windows']+=1
            assert c==code and len(b)==size
            l,r=left(b,a),right(b,z,x)
            if not l or not r:
                counts['anchorRefused']+=1
                continue
            v=U(b,a)
            counts['bounded']+=1
            if not 0<v<65536:
                counts['firstWordRefused']+=1
                continue
            sr=sum(bool(right(b,z+d,x)) for d in D)
            sl=sum(bool(left(b,a+d)) for d in D)
            if sr or sl:
                counts['shiftedAnchorRefused']+=1
                continue
            overlap=any(a<t and q<a+4 for q,t in old[h[:8],i])
            if overlap:
                counts['insidePriorLabel']+=1
                continue
            counts['scoped']+=1
            raw.append([h,i,c,cfg,a,z,sha256(b).hexdigest(),r[0],l[1]==0])
if mode=='original':assert not G
if mode=='net':
    groups=defaultdict(lambda:defaultdict(list))
    for q in sorted(raw):groups[q[2]][q[0]].append(q)
    raw=[q for c,files in sorted(groups.items()) for h in sorted(files)[:16] for q in files[h][:2]]
print(json.dumps(dict(counts=counts,rows=sorted(raw)),separators=(',',':'),sort_keys=True))
