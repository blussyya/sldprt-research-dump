import base64,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,R=map(Path,sys.argv[1:3]);mode=sys.argv[3]
rank=R.read_bytes()
load=lambda p:json.loads(p.read_bytes())
assert sha256(rank).hexdigest()==load(S/'EXP2329/ledger.json')['rankSHA256']
L,T='copiedNamingLink.savedSecond','parameterRelease.savedRelease'
W=[r for r in json.loads(rank)['rows'] if r[5:7]==[L,T] and r[8]=='Config-N-ResolvedFeatures']
assert len(W)==114 and sum(r[4]-r[3] for r in W)==40001
W=[r for r in W if r[4]-r[3] in (321,325)];assert len(W)==10
if mode=='scope':
    print(json.dumps(dict(rows=W)));sys.exit()
sys.path[:0]=[str(S/f'EXP{x}') for x in (1220,268)]
from check_legacy_release_prefixes import history_versions
from topology_naming_rows import naming
reader=(S/'EXP1655/find_topology_backups.py').read_text()
exec(compile(reader[:reader.index('A=')]+reader[reader.index('def word'):reader.index('out=[]')],
             str(S/'EXP1655/find_topology_backups.py'),'exec'),globals())
G=defaultdict(list)
for h,i,c,a,z,l,t,size,k in W:G[h,i].append((c,a,z,size))
old=defaultdict(list)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in load(S/f'EXP{n}/proposal.json'):old[h[:8],i].append((a,z))
for n,f,k in ((2181,'delta-and-ledger','delta'),(2283,'ledger','extractedDelta'),
              (2289,'ledger','extractedDelta'),(2297,'ledger','extractedDelta'),(2317,'ledger','extractedDelta'),
              (2329,'ledger','extractedDelta')):
    for h,i,j,ww in load(S/f'EXP{n}/{f}.json')[k]:
        assert j is None
        old[h[:8],i].extend((a,z) for a,z,*_ in ww)
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
counts=Counter();raw=[]
D=(-4,-2,2,4)
M=bytes.fromhex('ffff000003ffffffff00000000000080bf')
def left(b,a):
    if a<16 or a>len(b):return
    m=naming(b,a-16)
    if m and 0<m[2]<65536 and 700000000<=m[3]<=2200000000:return m

def fence(b,z):
    if z<31 or z+48>len(b) or b[z-31:z-14]!=M:return False
    v,zero,flag=struct.unpack_from('<3I',b,z)
    return v in hist and 0<v<=c and not zero and flag in (0,128,524416) and b[z+12:z+48]==bytes(36)

def both(b,p):
    x,y=rg(b,c,p),rg(b,c,p+112)
    return x is not None and x==y and x[0]==112 and b[p:p+19]==b[p+112:p+131]

for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    if c not in (8000,9000,10000):continue
    hist=set()
    for i,n,v in ss:
        if n.split('/')[-1]=='History':hist.update(history_versions(base64.b64decode(v,validate=True)))
    for i,n,v in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-([0-9]+)-ResolvedFeatures',n,re.I)
        if not m:continue
        g=G.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not g:continue
        cfg=int(m[1]);b=base64.b64decode(v,validate=True)
        if mode=='net':
            for x in re.finditer(re.escape(M),b):
                z=x.start()+31;p=z-303
                if p<34 or not fence(b,z) or not both(b,p):continue
                la=[p-d for d in (18,22) if left(b,p-d)]
                if len(la)==1:g.append((c,la[0],z,len(b)))
                elif la:counts['ambiguousNetWidth']+=1
        for code,a,z,size in g:
            counts['windows']+=1
            assert c==code and len(b)==size
            p=z-303
            assert p-a in (18,22)
            if not left(b,a) or not fence(b,z):
                counts['anchorRefused']+=1
                continue
            if not both(b,p):
                counts['pairGuardRefused']+=1
                continue
            if any(left(b,a+d) or fence(b,z+d) or both(b,p+d) for d in D):
                counts['shiftedFenceRefused']+=1
                continue
            offsets=[p+11,p+123]
            if any(x<t and q<x+4 for x in offsets for q,t in old[h[:8],i]):
                counts['priorOverlap']+=1;continue
            counts['scoped']+=1
            raw.append([h,i,c,cfg,a,z,sha256(b).hexdigest(),p])
if mode=='original':assert not G
print(json.dumps(dict(counts=counts,rows=sorted(raw)),separators=(',',':'),sort_keys=True))
