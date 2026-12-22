"""Verify the old PROFILE-boundary clock copy before assigning any offsets."""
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
sys.path[:0]=[str(S/x) for x in ('EXP203','EXP1160')]
from feature_nodes import body,candidates,clock,features_tag
from read_copied_native_word_candidates import name as read_name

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

WIDTHS={103:37,122:44,134:48}

def shape(b,a,z):
    if z-a not in WIDTHS:return None
    q=z-WIDTHS[z-a]
    if not raw_shape(b,q):return None
    return q,struct.unpack_from('<6I',b,q+6)

def raw_shape(b,q):
    if q<0 or q+30>len(b):return False
    if b[q:q+6]!=b'\x06'+bytes(5):return False
    v=struct.unpack_from('<6I',b,q+6)
    return v[0]==21040 and v[1] in (12,16,21,25) and all(22000<=k<=24000 for k in v[2:5]) and not v[5]

def match_counts(v,t):
    n=0; same=0; perm=0
    for row in t:
        if len(row['handles'])!=6:continue
        n+=1
        same+=tuple(row['handles'])==v
        perm+=sorted(row['handles'])==sorted(v)
    return [n,same,perm]

for h,c,raw in map(json.loads,sys.stdin):
    if mode=='net':assert h in NET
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
            for q0 in re.finditer(rb'(?=\x06'+bytes(5)+struct.pack('<I',21040)+b')',b):
                q=q0.start()
                if not raw_shape(b,q):continue
                tot['netRawPatterns']+=1
                for w,rel in WIDTHS.items():
                    z=q+rel; a=z-w
                    if z in F and a>=12:
                        J.append((c,a,z,len(b)))
        for cc,a,z,nn in J:
            if z-a not in WIDTHS:continue
            tot['fixedWidth']+=1
            typedleft=left(b,h,i,a)
            if typedleft:tot['typedNativeLeft']+=1
            r0=shape(b,a,z)
            if r0 is None:continue
            p,v=r0
            tot['boundedShape']+=1
            ctr=F.get(z)
            if ctr is None:
                tot['rightRefused']+=1;continue
            tot['typedRight']+=1
            same=match_counts(v,[ctr])
            distinct=match_counts(v,[f for k,f in F.items() if k!=z and k<p])
            later=match_counts(v,[f for k,f in F.items() if k>z])
            shifted=[j for j in sh if raw_shape(b,p+j)]
            assert not shifted
            siblings=[]
            for j,cfgj,bb,_,FF in streams:
                if cfgj==cfg:continue
                selected=[k for k,rr in FF.items() if (rr['id'],rr['name'])==(ctr['id'],ctr['name'])]
                sib=match_counts(v,[FF[k] for k in selected])
                if selected:siblings.append([j,cfgj,len(selected),sib])
            copies=[m.start() for m in re.finditer(re.escape(b[p:p+30]),b) if m.start()!=p]
            tot['exactOtherRawTupleOccurrences']+=len(copies)
            tot['rightCountSix']+=same[0]
            tot['rightOrderedMatch']+=same[1];tot['rightUnorderedMatch']+=same[2]
            tot['earlierCountSix']+=distinct[0]
            tot['earlierOrderedMatch']+=distinct[1];tot['earlierUnorderedMatch']+=distinct[2]
            tot['laterCountSix']+=later[0]
            tot['laterOrderedMatch']+=later[1];tot['laterUnorderedMatch']+=later[2]
            tot['siblingCountSix']+=sum(r[3][0] for r in siblings)
            tot['siblingOrderedMatch']+=sum(r[3][1] for r in siblings)
            tot['siblingUnorderedMatch']+=sum(r[3][2] for r in siblings)
            proof.append(dict(h=h,i=i,c=c,cfg=cfg,a=a,z=z,tupleAt=p,digest=sha256(b).hexdigest(),leftChecked=bool(typedleft),
                 rightId=ctr['id'],rightChildCount=len(ctr['handles']),rightCompare=same,earlier=distinct,later=later,
                 siblings=siblings,rawOtherTupleCount=len(copies),shifted=shifted))
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,rows=sorted(proof,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
