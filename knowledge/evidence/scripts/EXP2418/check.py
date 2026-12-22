"""Compare separately typed feature clocks with bytes before literal declarations."""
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
sys.path[:0]=[str(S/x) for x in ('EXP203','EXP191','EXP268')]
from feature_nodes import body,candidates,clock,features_tag
from manager import string
from topology_naming_rows import naming

rank=json.loads(R.read_bytes())['rows']
K=['copiedNamingLink.savedSecond','featureClassLiteral.newClassTag']
A=[r for r in rank if r[5:7]==K and r[-1]=='Config-N-ResolvedFeatures']
assert len(A)==115 and sum(r[4]-r[3] for r in A)==30884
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

def left(b,p):
    k=naming(b,p-16) if p>=16 else None
    if k and 0<k[2]<65536 and 700000000<=k[3]<=2200000000:return k[2:]
def right(b,p):
    if p<0:return
    m= re.match(rb'\xff\xff\x01\x00([\x03-\x64])\x00',b[p:p+6])
    if m:
        end=p+6+m[1][0]
        if end<=len(b) and re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]*',b[p+6:end]):return end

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
            J=[(c,z-d,z,len(b)) for q in re.finditer(rb'\xff\xff\x01\x00',b) for z in (q.start(),) for d in WIDTHS if right(b,z) and left(b,z-d)]
        D=defaultdict(lambda:defaultdict(list))
        for p,(ident,kind,sec,ft,tail) in F.items():
            if not (0<ident<65536 and 700000000<=sec<=2200000000):continue
            for label,word in (('exactFiletime',ft),('idUnix',struct.pack('<II',ident,sec)),
                               ('unixId',struct.pack('<II',sec,ident)),('idFiletime',struct.pack('<I',ident)+ft),
                               ('filetimeId',ft+struct.pack('<I',ident)),('fullTail',tail),
                               ('unixAlone',struct.pack('<I',sec))):
                D[len(word)][word].append((label,p))
        for cc,a,z,nn in J:
            if z-a not in WIDTHS:continue
            tot['widthCandidates']+=1
            if not left(b,a) or not right(b,z):
                tot['refusedTypedBoundaries']+=1;continue
            tot['bothTypedBoundaries']+=1
            if any(left(b,a+d) or right(b,z+d) for d in sh):
                tot['displacedFlank']+=1;continue
            tot['admitted']+=1
            K0=left(b,a)
            tot['leftKeyHasTypedSource']+=any((v[0],v[2])==K0 and pp<a for pp,v in F.items())
            windows=dict(earlier=0,following=0,right=0,local=0)
            shapes=Counter(); hits=[]; denied=[]; controls=[]
            def category(p):
                return 'earlier' if p<a else 'right' if p==z else 'following' if p>z else 'local'
            for p in F:windows[category(p)]+=1
            for w,tokens in sorted(D.items()):
                for i0 in range(a,z-w+1):
                    j=i0+w
                    data=tokens.get(b[i0:j])
                    if not data:continue
                    shaped=defaultdict(list)
                    for label,p in data:shaped[label].append((p,category(p)))
                    for label,own in sorted(shaped.items()):
                        if mode=='original' and any(x<j and i0<y for x,y in used[h,i]):
                            denied.append(label);continue
                        shapes[label]+=1
                        if label!='unixAlone' and len(own)==1 and own[0][1]=='earlier' and (F[own[0][0]][0],F[own[0][0]][2])==K0:
                            tot['uniqueFullLeftKeySource']+=1
                            controls.append([label,i0,j,own[0][0], bool(j-i0==8 and left(b,j)==K0),sum(b[i0+d:j+d]==b[i0:j] for d in sh if a<=i0+d and j+d<=z)])
                        if label!='unixAlone':hits.append([label,i0,j,own])
            tot['ownMatchesInNestedNaming']+=sum(t[4] for t in controls)
            tot['ownShifted']+=sum(t[5] for t in controls)
            tot.update(shapes)
            tot['hitExcludedByPrior']+=len(denied)
            tot['windowsWithEarlierSource']+=bool(windows['earlier'])
            proof.append(dict(h=h,i=i,c=c,cfg=cfg,a=a,z=z,digest=sha256(b).hexdigest(),
                              literalEnd=right(b,z),typedSources=windows,matches=shapes,hits=hits,controls=controls))
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,rows=sorted(proof,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
