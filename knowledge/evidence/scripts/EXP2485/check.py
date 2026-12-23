"""Compare bounded named-feature child arrays, apart from the checked feature clocks."""
import base64
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import re
import sys
from xml.etree import ElementTree as ET
import zlib

S,R,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(S/x) for x in ('EXP203','EXP191')]
from feature_nodes import body,candidates,features_tag
from manager import string

rank=json.loads(R.read_bytes())['rows']
K=['parameterDisplayTail.emptyCString','feature.name']
A=[r for r in rank if r[5:7]==K and r[-1]=='Config-N-ResolvedFeatures']
assert len(A)==284 and sum(r[4]-r[3] for r in A)==45657
W=defaultdict(list)
for h,i,c,a,z,_,_,n,_ in A:W[h,i].append((c,a,z,n))
used=defaultdict(list)
def load(path):return json.loads(path.read_bytes())
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json'),
              (2345,'extractedDelta','ledger.json'),(2351,'extractedDelta','ledger.json'),
              (2355,'extractedDelta','ledger.json'),(2361,'extractedDelta','ledger.json'),
              (2363,'extractedDelta','ledger.json')):
    for h,i,j,rs in load(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286):
    for h,i,a,b,*_ in load(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,b))
L=load(S/'EXP2345/ledger.json')
assert sha256(R.read_bytes()).hexdigest()==L['rankSHA256']
if mode=='scope':
    print(json.dumps(dict(rows=sorted(W)),separators=(',',':')));raise SystemExit

I=defaultdict(dict)
if mode=='original':
    for h,i,a,z,q,p,t,end,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
        I[h,i][a]=[z,q,p,t,end,k]
NET={q['h'] for q in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if q['group']=='net'}
G=bytes.fromhex('231dd571da8148a2a85898b21b89ef99')
EMPTY=bytes.fromhex('fffeff00')
WIDTHS=tuple(sorted({z-a for _,_,_,a,z,*_ in A}))
HANDLE={162:36,170:40,194:36}
sh=(-4,-2,2,4)
tot=Counter({k:0 for k in ('hits','shifted','shiftTrials','copiesWithTypedChild',
    'copiesWithUniqueTypedChild','copiesTouchRightFence','copiesTouchLeftFence',
    'hitsInShortFrame','hitsWithSiblingCopy','hitsWithLaterLocalSource',
    'hitsInExistingSparseMapping')})
proof=[]
def keywords(name,b):
    if name.endswith('__ZLB'):
        assert b.startswith(G)
        p=16;x=[]
        while p+8<=len(b):
            n,c=struct.unpack_from('<II',b,p);p+=8
            if n==c==0:
                assert p==len(b)
                b=b''.join(x); break
            assert n and c and p+c<=len(b)
            de=zlib.decompressobj();t=de.decompress(b[p:p+c]);p+=c
            assert de.eof and not de.unused_data and len(t)==n
            x.append(t)
        else: raise ValueError('Keywords terminator missing')
    assert b'<!DOCTYPE' not in b.upper()
    return {(int(x.get('id')),x.get('Name'),x.get('Type') or x.tag) for x in ET.fromstring(b if b.startswith(b'<') else b[1:]).iter()
            if x.get('Name') and x.get('id') and x.get('id').isdigit()}

def u(b,p):
    return struct.unpack_from('<H',b,p)[0]

def counted_empty(b,p):
    if p<4 or b[p-4:p]!=EMPTY:return False
    q,text=string(b,p-4)
    return q==p and not text

for h,c,raw in map(json.loads,sys.stdin):
    if mode=='net':assert h in NET
    kw=set()
    for _,name,x in raw:
        if 'keywords' in name.lower():
            try: kw|=keywords(name,base64.b64decode(x))
            except (AssertionError,ValueError,ET.ParseError,struct.error,zlib.error):pass
    names=defaultdict(set)
    for k,n,t in kw:names[k,n].add(t)
    def index(b,c,i,original=False):
        F={}; children={}; candidates0={}; node_ids=defaultdict(list)
        try:N=list(candidates(b,features_tag(b)))
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):N=[]
        for j,(p,z,k,name) in enumerate(N):
            try:y,_=body(b,z,N[j+1][0] if j+1<len(N) else len(b),c)
            except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
            if not y:continue
            candidates0[p]=[z,*y[:4],k]
            if original and candidates0[p]!=I[h,i].get(p):continue
            if len(names[k,name])!=1:continue
            F[p]=k
            node_ids[k].append(p)
            q,_,_,end,nslots=y
            if nslots==1 and u(b,q-2):
                children[p]=(q-6,q,u(b,q-2))
        return F,children,candidates0,node_ids
    sibling={}
    frames=[]
    for i,n,x in raw:
        cfg=re.search(r'Config-(\d+)-ResolvedFeatures$',n,re.I)
        if cfg is None:continue
        b=base64.b64decode(x)
        F,children,candidates0,node_ids=index(b,c,i,mode=='original' and (h,i) in W)
        sibling[i]={b[l:r+4] for _,(l,r,_) in children.items()}
        frames.append((i,int(cfg[1]),b,F,children,candidates0,node_ids))

    for i,cfg,b,F,children,candidates0,node_ids in frames:
        J=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not J:continue
        tot['rfStreams']+=1
        if mode=='original':assert all(c==cc and len(b)==nn for cc,_,_,nn in J)
        tot['typedOneChildNonzero']+=len(children)
        others=set().union(*(S for j,S in sibling.items() if j!=i))
        by=defaultdict(list)
        for p,(a0,z0,nslots) in children.items():
            by[b[a0:z0+4]].append((p,a0,z0,nslots))
        if mode=='net':
            J=[(c,z-d,z,len(b)) for z in candidates0 for d in WIDTHS if counted_empty(b,z-d)]
        for cc,a,z,nn in J:
            if z-a not in WIDTHS:continue
            tot['widthCandidates']+=1
            if not counted_empty(b,a) or z not in F:
                tot['refusedTypedBoundaries']+=1;continue
            tot['bothTypedBoundaries']+=1
            if any(counted_empty(b,a+d) or z+d in candidates0 for d in sh):
                tot['displacedFlank']+=1;continue
            tot['admitted']+=1
            s0=b[a:z]
            q=z-HANDLE[z-a] if z-a in HANDLE else -1
            shortFrame=q>=a and 0x8000<=u(b,q)<65535 and 0x8000<=u(b,z-2)<65535 and b[q+2:z-14]==bytes(z-q-16)
            tot['shortFrameWindows']+=shortFrame
            found=set()
            for h0 in range(a,z-9):
                if u(b,h0+2)!=1:continue
                if b[h0:h0+10] in others:found.add(h0)
            tot['siblingSites']+=len(found)
            tot['windowsWithSiblingSource']+=bool(others)
            tot['windowsWithAnyEarlierTyped']=tot.get('windowsWithAnyEarlierTyped',0)+any(p<a for p in F)
            tot['windowsWithEligibleEarlier']=tot.get('windowsWithEligibleEarlier',0)+any(p<a and q+4<=a for p,(_,q,_) in children.items())
            tot['windowsWithTypedChildEarlier']+=any(p<a and q+4<=a and len(node_ids[k])==1 and node_ids[k][0]!=p for p,(_,q,k) in children.items())
            for token,src in by.items():
                earlier=[v for v in src if v[0]<a and v[2]+4<=a]
                if not earlier:
                    tot['rightOrLaterOnlySites']+=sum(1 for _ in re.finditer(b'(?='+re.escape(token)+b')',s0))
                    continue
                for hit in re.finditer(b'(?='+re.escape(token)+b')',s0):
                    x=a+hit.start(); e=x+len(token)
                    shifts=sum(b[x+d:e+d]==token for d in sh if a<=x+d and e+d<=z)
                    collisions=len(src)-len(earlier)
                    children_typed=sorted({w for p,_,_,k in earlier for w in node_ids[k] if len(node_ids[k])==1 and w!=p})
                    tot['copiesWithTypedChild']+=bool(children_typed)
                    tot['copiesWithUniqueTypedChild']+=len(children_typed)==1
                    tot['copiesTouchRightFence']+=e==z
                    tot['copiesTouchLeftFence']+=x==a
                    tot['hits']+=1;tot['shifted']+=shifts
                    tot['hitsInShortFrame']+=shortFrame
                    tot['hitsWithSiblingCopy']+=x in found
                    tot['hitsWithLaterLocalSource']+=bool(collisions)
                    for d in sh:
                        if a<=x+d and e+d<=z:
                            tot['shiftTrials']+=1
                    tot['hitsInExistingSparseMapping']+=any(lo<e and x<hi for lo,hi in used[h,i])
                    proof.append([h,i,c,cfg,a,z,x,e,[v[:3] for v in earlier],children_typed,collisions,shifts,sha256(b).hexdigest()])
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,rows=sorted(proof,key=lambda r:r[:8])),sort_keys=True,separators=(',',':')))
