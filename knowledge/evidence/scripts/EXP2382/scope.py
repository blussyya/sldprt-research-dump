import base64,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,R=map(Path,sys.argv[1:3]); mode=sys.argv[3]
rank=R.read_bytes()
assert sha256(rank).hexdigest()==json.loads((S/'EXP2317/ledger.json').read_text())['rankSHA256']
W=[r for r in json.loads(rank)['rows'] if r[5:7]==['copiedNamingLink.savedSecond','topologyComponent.innerTag'] and r[8]=='Config-N-ResolvedFeatures']
assert len(W)==426 and sum(r[4]-r[3] for r in W)==34215
if mode=='scope':
    print(json.dumps(dict(rows=W))); sys.exit()
sys.path[:0]=[str(S/f'EXP{x}') for x in (266,567,268)]
from short_reference_prefixes import body_width,component,KEY,short
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
G=defaultdict(list)
for h,i,c,a,z,l,t,n,k in W: G[h,i].append((c,a,z,n))
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
census=Counter(); rows=[]
H=lambda b,x:struct.unpack_from('<H',b,x)[0]
def key(b,a):
    if a<0 or a+16>len(b):return
    m=naming(b,a)
    if m and 0<=m[1]<0x7fff and 0<m[2]<65536 and 700000000<=m[3]<=2200000000:return m
def right(b,z,w):
    q=z+2+w+3
    if z<2 or q+54>len(b) or not short(H(b,z-2)):return
    if prefix(b,q) and component(b,q,w)==z+2:
        x,y=struct.unpack_from('<2I',b,z+9)
        if 0<x<65536 and x==y:return x
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    for i,n,data in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        assert m
        b=base64.b64decode(data,validate=True); w=body_width(c)
        cfg=int(m[1]); census['streams']+=1
        if mode=='original':
            intervals=G.pop((h,i),[])
        else:
            intervals=[]
            for hit in re.finditer(re.escape(KEY),b):
                z=hit.start()-20-2-w-3
                if not right(b,z,w):continue
                intervals.extend((c,z-k,z,len(b)) for k in (38,142) if key(b,z-k-16))
        for code,a,z,size in intervals:
            assert c==code and size==len(b)
            census['windows']+=1
            k=key(b,a-16); atom=right(b,z,w)
            if not k or not atom:
                census['flankRefused']+=1
                census['leftRefused']+=not k; census['rightRefused']+=not atom
                continue
            for p in range(a,z-15):
                if mode=='net' and p-a!={38:4,142:8}[z-a]:continue
                t=key(b,p)
                if not t or t[:2]!=k[:2] or t[2]==k[2] or t[3]==k[3]:continue
                if k[1]==0:
                    census['unresolvedZeroDocumentFrame']+=1
                    continue
                offsets=[j for j in (-4,-2,2,4) if (v:=key(b,p+j)) and v[:2]==k[:2]]
                census['shape']+=1
                rows.append(dict(h=h,i=i,c=c,cfg=cfg,a=a,z=z,p=p,guard=not offsets,digest=sha256(b).hexdigest()))
assert mode!='original' or not G
print(json.dumps(dict(counts=census,rows=sorted(rows,key=lambda r:(r['h'],r['i'],r['p']))),separators=(',',':'),sort_keys=True))
