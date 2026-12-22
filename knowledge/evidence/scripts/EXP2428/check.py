"""Compare exact saved naming bytes before checked feature boundaries."""
import base64
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
import lzma
import re
from pathlib import Path
import struct
import re
import sys
from xml.etree import ElementTree as ET
import zlib

S,R,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(S/x) for x in ('EXP203','EXP1160','EXP567','EXP268','EXP266')]
from feature_nodes import body,candidates,clock,features_tag
from read_copied_native_word_candidates import name as read_name
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming
from short_reference_prefixes import KEY

rank=json.loads(R.read_bytes())['rows']
K=['checkedCopiedName.nativeWord7','feature.name']
A=[r for r in rank if r[5:7]==K and r[-1]=='Config-N-ResolvedFeatures']
assert len(A)==151 and sum(r[4]-r[3] for r in A)==31766
W=defaultdict(list)
for h,i,c,a,z,_,_,n,_ in A:W[h,i].append((c,a,z,n))
used=defaultdict(list)
def load(path):return json.loads(path.read_bytes())
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json'),
              (2345,'extractedDelta','ledger.json')):
    for h,i,j,rs in load(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in load(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,b))
L=load(S/'EXP2371/ledger.json')
assert sha256(R.read_bytes()).hexdigest()==L['rankSHA256']
if mode=='scope':
    print(json.dumps(dict(rows=sorted(W)),separators=(',',':')));raise SystemExit

I=defaultdict(dict)
if mode=='original':
    for h,i,a,z,q,p,t,end,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
        I[h,i][a]=[z,q,p,t,end,k]
NET={q['h'] for q in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if q['group']=='net'}
C=defaultdict(dict)
suffix='original' if mode=='original' else 'net'
for k,i,p,ty,w,words,_ in json.load(lzma.open(S/'EXP1160'/f'{suffix}-copied-native-words.json.xz')):
    if w==3:
        assert p+12 not in C[k,i]
        C[k,i][p+12]=(ty,words)
SENT=bytes([255])*16
G=bytes.fromhex("231dd571da8148a2a85898b21b89ef99")
sh=(-4,-2,2,4)
tot=Counter(); out=[]; proof=[]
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

def left(b,h,i,a):
    known=C[h[:8],i].get(a)
    if known is None:return None
    ty,values=known
    assert list(struct.unpack_from('<3i',b,a-12))==values
    t=read_name(b,a-12)
    assert t is not None and 720000000<=t['stamp']<=2200000000
    return ty,t

WIDTHS={z-a for _,_,_,a,z,*_ in A}
old=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
for h,c,raw in map(json.loads,sys.stdin):
    if mode=='net':
        assert h in NET
        if h in old:continue
    kw=set()
    for _,name,x in raw:
        if 'keywords' in name.lower():
            try:kw|=keywords(name,base64.b64decode(x))
            except (AssertionError,ValueError,ET.ParseError,struct.error,zlib.error):pass
    names=defaultdict(set)
    for k,n,t in kw:names[k,n].add(t)
    streams=[]
    for i,n,x in raw:
        cfg=re.search(r'Config-(\d+)-ResolvedFeatures$',n,re.I)
        if cfg is None:continue
        b=base64.b64decode(x);cfg=int(cfg[1])
        J=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original':assert all(c==cc and len(b)==size for cc,a,z,size in J)
        F={}
        try:N=list(candidates(b,features_tag(b)))
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):N=[]
        for j,(p,z,k,nm) in enumerate(N):
            try:y,_=body(b,z,N[j+1][0] if j+1<len(N) else len(b),c)
            except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
            if not y:continue
            rec=[z,*y[:4],k]
            if mode=='original' and rec!=I[h,i].get(p):continue
            if len(names[k,nm])!=1:continue
            size=y[-1];stop=y[0]
            assert size>=0 and stop-2*size>=z+4
            F[p]=dict(id=k,name=nm,handles=struct.unpack_from(f'<{size}H',b,stop-2*size),kind=next(iter(names[k,nm])))
        streams.append((i,cfg,b,J,F))
    for i,cfg,b,J,F in streams:
        if mode=='original' and not J:continue
        tot['rfStreams']+=1
        if mode=='net':
            J=[(c,a,z,len(b)) for a in C[h[:8],i] for w in sorted(WIDTHS) for z in (a+w,) if z in F and a>=28]
        tokens=defaultdict(list)
        for m in re.finditer(re.escape(KEY),b):
            p=m.start()-22
            if not prefix(b,p+2):continue
            k=naming(b,p+40)
            if not (k and 0<k[2]<65536 and 700000000<=k[3]<=2200000000):continue
            for v,w in ((p,p+40),(p+40,p+56),(p,p+56)):
                tokens[b[v:w]].append([v,w])
        if mode=='net':
            for z in sorted(F):
                for back in (344,408,420):
                    p=z-back
                    if p<0 or not prefix(b,p+2):continue
                    tot['rightRelativePrefix']+=1
                    source=[v for v in tokens.get(b[p:p+40],[]) if v[1]<=p]
                    if not source:continue
                    shifts=sum(b[p+d:p+40+d]==b[p:p+40] for d in sh)
                    tot['rightRelativeCopies']+=1
                    tot['rightRelativeShifted']+=shifts
                    proof.append([h,i,c,cfg,None,z,p,p+40,source,shifts,sha256(b).hexdigest()])
        for cc,a,z,nn in J:
            tot['candidateWindows']+=1
            L0=left(b,h,i,a)
            if not L0 or z not in F:continue
            if any(a+d in C[h[:8],i] or z+d in F for d in sh):
                tot['phaseRefused']+=1;continue
            tot['bothFlanks']+=1
            tot['width'+str(z-a)]+=1
            tot['earlierSource']+=any(v[1]<=a for values in tokens.values() for v in values)
            for w in (16,40,56):
                for q in range(a,z-w+1):
                    src=tokens.get(b[q:q+w],[])
                    if not any(v[1]<=a for v in src):continue
                    shifts=sum(b[q:q+w]==b[q+d:q+w+d] for d in sh if a<=q+d and q+w+d<=z)
                    tot['repeat'+str(w)]+=1
                    proof.append([h,i,c,cfg,a,z,q,q+w,src,shifts,sha256(b).hexdigest()])
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,rows=sorted(proof,key=lambda v:(v[0],v[1],v[5],v[6]))),sort_keys=True,separators=(',',':')))
