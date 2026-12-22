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
sys.path[:0]=[str(S/x) for x in ('EXP203','EXP191')]
from feature_nodes import body,candidates,clock,features_tag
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
WIDTHS=(162,170,194)
HANDLE={162:36,170:40,194:36}
sh=(-4,-2,2,4)
tot=Counter(); proof=[]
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
    b_by=[]
    for i,n,x in raw:
        cfg=re.search(r'Config-(\d+)-ResolvedFeatures$',n,re.I)
        if cfg is None:continue
        J=W.pop((h,i),[]) if mode=='original' else []
        cfg=int(cfg[1]);b=base64.b64decode(x)
        if mode=='original' and not J:continue
        tot['rfStreams']+=1
        if mode=='original':assert all(c==cc and len(b)==nn for cc,_,_,nn in J)
        F={}; candidates0={}
        try:N=list(candidates(b,features_tag(b)))
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):N=[]
        for j,(p,z,k,name) in enumerate(N):
            try: y,_=body(b,z,N[j+1][0] if j+1<len(N) else len(b),c)
            except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
            if not y:continue
            candidates0[p]=[z,*y[:4],k]
            if mode=='original' and candidates0[p]!=I[h,i].get(p):continue
            sec=clock(b,y[2]+46)
            if len(names[k,name])!=1:continue
            F[p]=(k,names[k,name],sec,b[y[2]+46:y[2]+54],b[y[2]:y[3]])
        if mode=='net':
            J=[(c,z-d,z,len(b)) for z in candidates0 for d in WIDTHS if counted_empty(b,z-d)]
        for cc,a,z,nn in J:
            if z-a not in WIDTHS:continue
            tot['threeWidths']+=1
            if not counted_empty(b,a) or z not in F:
                tot['refusedTypedBoundaries']+=1;continue
            tot['bothTypedBoundaries']+=1
            if any(counted_empty(b,a+d) or z+d in candidates0 for d in sh):
                tot['displacedFlank']+=1;continue
            tot['admitted']+=1
            q=z-HANDLE[z-a]
            shortFrame=(0x8000<=u(b,q)<65535 and 0x8000<=u(b,z-2)<65535 and b[q+2:z-14]==bytes(z-q-16))
            tot['shortFrame']+=shortFrame
            windows=dict(earlier=0,following=0,right=0,local=0)
            shapes=Counter(); hits=[]; denied=[]
            D={}
            for p,(ident,kind,sec,ft,tail) in F.items():
                if not (0<ident<65536 and 700000000<=sec<=2200000000):continue
                category='earlier' if p<a else 'right' if p==z else 'following' if p>z else 'local'
                windows[category]+=1
                for label,word in (('exactFiletime',ft),('idUnix',struct.pack('<II',ident,sec)),
                                   ('unixId',struct.pack('<II',sec,ident)),('idFiletime',struct.pack('<I',ident)+ft),
                                   ('filetimeId',ft+struct.pack('<I',ident)),('fullTail',tail),
                                   ('unixAlone',struct.pack('<I',sec))):
                    D.setdefault((label,word),[]).append((p,category))
            for (label,token),own in D.items():
                if len(token)>z-a:continue
                for p0 in re.finditer(re.escape(token),b[a:z]):
                    i0=a+p0.start();j=i0+len(token)
                    if mode=='original' and any(x<j and i0<y for x,y in used[h,i]):
                        denied.append(label);continue
                    shapes[label]+=1
                    if label!='unixAlone':hits.append([label,i0,j,own])
            tot.update(shapes)
            tot['hitExcludedByPrior']+=len(denied)
            tot['windowsWithEarlierSource']+=bool(windows['earlier'])
            proof.append(dict(h=h,i=i,c=c,cfg=cfg,a=a,z=z,digest=sha256(b).hexdigest(),
                              rightId=F[z][0],typedSources=windows,matches=shapes,hits=hits,shortFrame=shortFrame))
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,rows=sorted(proof,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
