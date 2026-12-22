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
L=load(S/'EXP2345/ledger.json')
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

def guard(b,c,q):
    width, mult = {11000:(24,2),15000:(36,3)}[c]
    if q<width or q+70>len(b):return False
    return (b[q-width:q-width+16]==SENT and b[q-width+16:q]==bytes(width-16)
       and b[q+8:q+10]==bytes(2)
       and struct.unpack_from('<2I',b,q+10) in ((1,1),(3,1))
       and b[q+18:q+22]==bytes(4)
       and 0<struct.unpack_from('<H',b,q+22)[0]<32767
       and b[q+24:q+38]==bytes(14)
       and b[q+38:q+38+4*mult]==struct.pack('<i',-12345)*mult
       and b[q+38+4*mult:q+42+4*mult]==bytes(4)
       and struct.unpack_from('<I',b,q+42+4*mult)[0]==c)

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
        cfg=int(cfg[1]);b=base64.b64decode(x);tot['rfStreams']+=1
        if mode=='original' and not J:continue
        if mode=='original':
            assert all(c==cc and len(b)==nn for cc,_,_,nn in J)
            for _,a,z,_ in J:
                tot['windows']+=1
                assert left(b,h,i,a)
                tot['leftNativeNameReread']+=1
        if c not in (11000,15000):continue
        tot['versionEligibleStreams']+=1
        F={}
        try: nodes=list(candidates(b,features_tag(b)))
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):nodes=[]
        for j,(p,z,k,name) in enumerate(nodes):
            try:y,_=body(b,z,nodes[j+1][0] if j+1<len(nodes) else len(b),c)
            except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
            if not y:continue
            rec=[z,*y[:4],k]
            if mode=='original' and rec!=I[h,i].get(p):continue
            F[p]=(rec,name,clock(b,y[2]+46),names[k,name])
        b_by.append((i,cfg,b,J,F))
    for i,cfg,b,J,F in b_by:
        d=24 if c==11000 else 36
        rights={202,274} if c==11000 else {210,282}
        for mm in re.finditer(re.escape(SENT),b):
            q=mm.start()+d
            if not guard(b,c,q):continue
            tot['fullLayouts']+=1
            if mode=='original':
                K0=[(a,z) for _,a,z,_ in J if a<=q-d and z-q in rights]
            else:
                K0=[]
                key0=struct.unpack_from('<II',b,q)
                known=[row for k,row in F.items() if k<q and (row[0][-1],row[2])==key0 and row[-1]=={'Plane'}]
                tot['layoutOnlyEarlierPlanePair']+=len(known)==1
                tot['layoutOnlyFollowingTypedName']+=any(q+dz in F and F[q+dz][-1] for dz in rights)
                for dz in rights:
                    z=q+dz
                    possible=[a for a in C[h[:8],i] if z-a in {r[4]-r[3] for r in A if r[2]==c} and a<=q-d]
                    if len(possible)==1:K0.append((possible[0],z))
            for a,z in K0:
                tot['layoutWithNativeLeft']+=1
                n=left(b,h,i,a)
                if n is None or z not in F or not F[z][-1]:
                    tot['rightOrKeywordsRefusal']+=1;continue
                key=struct.unpack_from('<II',b,q)
                if not (0<key[0]<65536 and 720000000<=key[1]<=2200000000):continue
                sameid=[k for k,row in F.items() if k<q and row[0][-1]==key[0] and row[-1]]
                allhit=[(k,row[0][-1]) for k,row in F.items() if row[2]==key[1] and row[-1]]
                own=[k for k in sameid if F[k][2]==key[1]]
                shifts=[sum((row[0][-1],row[2])==struct.unpack_from('<II',b,q+x) and bool(row[-1]) for row in F.values()) for x in sh]
                shifted_layout=[guard(b,c,q+x) for x in sh]
                siblings=[]
                for j,jcfg,bb,_,FF in b_by:
                    if cfg==jcfg:continue
                    hits=[[k,rr[0][-1]] for k,rr in FF.items() if (rr[0][-1],rr[2])==key and rr[-1]]
                    siblings.append([j,jcfg,hits])
                row=dict(h=h,i=i,cfg=cfg,c=c,a=a,z=z,digest=sha256(b).hexdigest(),at=q,source=own,
                    sourceRoles=[sorted(F[k][-1]) for k in own],idNodes=sameid,
                    sameSecondNames=len(allhit),followingRole=sorted(F[z][-1]),followingId=F[z][0][-1],
                    leftNameSameKey=(n[1]['owner'],n[1]['stamp'])==key,leftType=n[0],
                    shiftedPair=shifts,shiftedLayout=shifted_layout,otherNumberedRF=siblings)
                proof.append(row)
                if len(own)==1 and len(sameid)==1 and not any(shifts+shifted_layout):
                    tot['uniqueExactKeywordFeaturePair']+=1
                    if mode=='original':
                        assert all(q+8<=x or y<=q for x,y in used[h,i])
                        assert row['sourceRoles']==[['Plane']]
                        out.extend([[h,i,q,q+4,'shortPlanePrelude.referencedPlaneFeatureIdLE32','outside',a,z,*K,row['digest']],
                                    [h,i,q+4,q+8,'shortPlanePrelude.referencedPlaneSavedSecondLE32','outside',a,z,*K,row['digest']]])
if mode=='original':assert not W
print(json.dumps(dict(mode=mode,counts=tot,rows=sorted(proof,key=lambda r:(r['h'],r['i'],r['a'])),proposal=sorted(out)),sort_keys=True,separators=(',',':')))
