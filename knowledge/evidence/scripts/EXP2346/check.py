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
import sys
from xml.etree import ElementTree as ET
import zlib

S,R,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(S/x) for x in ('EXP203','EXP210')]
from feature_nodes import body,candidates,clock,features_tag
from header_logs import declare

rank=json.loads(R.read_bytes())['rows']
A=[r for r in rank if r[5:7]==['feature.tail','feature.name'] and r[-1]=='Config-N-ResolvedFeatures']
assert len(A)==298 and sum(r[4]-r[3] for r in A)==27140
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
L=load(S/'EXP2345/ledger.json')
assert sha256(R.read_bytes()).hexdigest()==L['rankSHA256']
if mode=='scope':
    print(json.dumps(dict(rows=sorted(W)),separators=(',',':')));raise SystemExit

I=defaultdict(dict)
if mode=='original':
    for h,i,a,z,q,p,t,end,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
        I[h,i][a]=[z,q,p,t,end,k]
NET={q['h'] for q in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if q['group']=='net'}
D=declare('moProfileFeature_c')
G=bytes.fromhex('231dd571da8148a2a85898b21b89ef99')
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
    return {(int(x.get('id')),x.get('Name')) for x in ET.fromstring(b if b.startswith(b'<') else b[1:]).iter()
            if x.get('Name') and x.get('id') and x.get('id').isdigit()}

def lead(b,a,z):
    p=z-len(D)
    return a>=0 and z<=len(b) and z-a==135 and b[p:z]==D and b[p-18:p-14]==bytes([255])*4 and b[p-6:p]==b'\x02\0\x01\0\0\0'

for h,c,raw in map(json.loads,sys.stdin):
    if mode=='net':assert h in NET
    b_by=[]; kw=set()
    for i,n,x in raw:
        if not n.lower().endswith('-resolvedfeatures'):
            if 'keywords' in n.lower():
                try: kw|=keywords(n,base64.b64decode(x))
                except (AssertionError,ValueError,ET.ParseError,struct.error,zlib.error): pass
            continue
        J=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not J:continue
        cfg=int(re.search(r'Config-(\d+)-ResolvedFeatures$',n,re.I)[1])
        b=base64.b64decode(x)
        tot['rfStreams']+=1
        tot['code9000RF']+=c==9000
        tot['literalProfileClasses']+=b.count(D)
        tot['code9000ProfileClasses']+=(b.count(D) if c==9000 else 0)
        if mode=='original':assert all(c==cc and len(b)==nn for cc,_,_,nn in J)
        F={}
        try: nodes=list(candidates(b,features_tag(b)))
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):nodes=[]
        for j,(p,z,k,name) in enumerate(nodes):
            stop=nodes[j+1][0] if j+1<len(nodes) else len(b)
            try: y,_=body(b,z,stop,c)
            except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
            if not y:continue
            rec=[z,*y[:4],k]
            if mode=='original' and rec!=I[h,i].get(p):continue
            F[p]=(rec,name)
        b_by.append((i,cfg,b,J,F))
    for i,cfg,b,J,F in b_by:
        if mode=='net':
            p=0
            while (p:=b.find(D,p))>=0:
                z=p+len(D);a=z-135;p+=1
                if lead(b,a,z): J.append((c,a,z,len(b)))
        for cc,a,z,L0 in J:
            tot['windows']+=1
            if c!=9000 or not lead(b,a,z):continue
            tot['profileLayout']+=1
            p=z-len(D); q=p-14
            left=[(k,v) for k,v in F.items() if v[0][-2]+4==a]
            if z not in F or len(left)!=1:
                tot['noBothFlanks']+=1;continue
            u,(v,nm)=left[0]; rv,rnm=F[z]
            p0=v[3]+46; pp=rv[3]+46
            sec=clock(b,q)
            vals=[(k,row[0][-1]) for k,row in F.items()
                  if 700000000<=sec<=2200000000 and clock(b,row[0][3]+46)==sec]
            rawhits=[k for k,row in F.items() if b[row[0][3]+46:row[0][3]+54]==b[q:q+8]]
            shifts=[sum(clock(b,q+d)==clock(b,row[0][3]+46) for row in F.values()) for d in sh]
            shifted_layout=[lead(b,a+d,z+d) for d in sh]
            siblings=[]
            for j,jcfg,bb,_,FF in b_by:
                if cfg==jcfg:continue
                sr=[k for k,row in FF.items() if row[0][-1]==v[-1] and row[1]==nm and clock(bb,row[0][3]+46)==sec]
                siblings.append([j,jcfg,len(sr)])
            row=dict(h=h,i=i,cfg=cfg,c=c,a=a,z=z,digest=sha256(b).hexdigest(),clockAt=q,priorClockAt=p0,
                     leftNode=[u,v[-1]],rightNode=[z,rv[-1]],followingSecond=clock(b,pp)==sec,
                     exactSecondNodeHits=vals,rawNodeHits=rawhits,shiftedClock=shifts,shiftedLayout=shifted_layout,
                     flippedSecond=clock(b,q,True)==clock(b,p0),otherNumberedRF=siblings,
                     keywordLeft=(v[-1],nm) in kw,keywordRight=(rv[-1],rnm) in kw)
            row['shiftedFlanks']=[sum(x[0][-2]+4==a+d for x in F.values())+int(z+d in F) for d in sh]
            proof.append(row)
            if len(vals)==1 and vals[0][0]==u and rawhits==[u] and not any(shifts+shifted_layout+row['shiftedFlanks']) and not row['flippedSecond'] and not row['followingSecond']:
                tot['exactRawOwnPriorClock']+=1
                if mode=='original':
                    assert all(q+8<=x or y<=q for x,y in used[h,i])
                    out.append([h,i,q,q+8,'profilePrelude.exactPriorNamedFiletimeCopy','outside',a,z,*A[0][5:7],row['digest']])
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,rows=sorted(proof,key=lambda r:(r['h'],r['i'],r['a'])),proposal=sorted(out)),sort_keys=True,separators=(',',':')))
