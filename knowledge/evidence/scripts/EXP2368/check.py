"""Check the typed feature pair inside fixed ordinary Config-N document gaps."""
from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
import base64,gzip,json,lzma,re,struct,sys

S,R,M=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(S/x) for x in ('EXP330','EXP188','EXP203','EXP210')]
from external_document_spans import EXTERNAL,read as external
from references import tag
from feature_nodes import body,candidates,clock,features_tag
from header_logs import read as logs,EPOCH

K=['indexedExternalDocument.configurationCString','indexedExternalDocument.shortClassTag']
rank=R.read_bytes()
ledger=json.loads((S/'EXP2361/ledger.json').read_bytes())
assert sha256(rank).hexdigest()==ledger['rankSHA256']
A=[r for r in json.loads(rank)['rows'] if r[5:7]==K and r[-1]=='Config-N' and r[4]-r[3]==30]
assert len(A)==206 and len({r[0] for r in A})==2
W=defaultdict(list)
for h,i,c,a,z,_,_,n,_ in A:W[h,i].append((c,a,z,n))
if M=='scope':
    print(json.dumps(dict(rows=[[h] for h in sorted({h for h,i in W})])));raise SystemExit
used=defaultdict(list)
def load(path):return json.loads(path.read_bytes())
for n,key,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
   (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),(2317,'extractedDelta','ledger.json'),
   (2329,'extractedDelta','ledger.json'),(2345,'extractedDelta','ledger.json'),(2351,'extractedDelta','ledger.json'),
   (2355,'extractedDelta','ledger.json'),(2361,'extractedDelta','ledger.json')):
    for h,i,j,rr in load(S/f'EXP{n}'/f)[key]:
        assert j is None
        used[h,i].extend((a,z) for a,z,*_ in rr)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in load(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,z))
original=M=='original'
NET={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
IX=defaultdict(dict)
for h,i,a,z,q,p,t,end,k,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    IX[h,i][a]=[z,q,p,t,end,k]
OLD={(r[0],r[1],r[4]):r for r in json.load(lzma.open(S/'EXP493/original.json.xz'))['ranges'] if r[3]=='Config-N'}
C=Counter(); result=[]; proposal=[]; sh=(-4,-2,2,4)
def parse_objects(b,code):
    out={}
    for m in re.finditer(re.escape(EXTERNAL),b):
        d,p=m.span()
        try:
            hh,_,_,_,_,end,_=external(b,p,code)
            roles=[tag(b,item[0],len(b))[1] for item in hh]
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
        if [r[2] for r in roles]!=['declaration','class'] or roles[0][3]!='moCStringHandle_c':continue
        k=roles[1][3]
        if not 3<=k<=32761:continue
        expected=struct.pack('<3H',0x8000|(k-2),k+1,k+2)
        for target in re.finditer(re.escape(expected),b[end:]):
            a=end+target.start()
            try: _,_,p,_,conf,z,_=external(b,a+2,code)
            except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):continue
            assert p==a+6
            out.setdefault(a,set()).add((z,conf,d,end))
    return {a:next(iter(x)) for a,x in out.items() if len(x)==1}
def nodes(h,i,b,code):
    F=[]
    try:N=list(candidates(b,features_tag(b)))
    except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):return F
    for j,(a,z,k,nm) in enumerate(N):
        try:v,_=body(b,z,N[j+1][0] if j+1<len(N) else len(b),code)
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
        if not v:continue
        if original and IX[h,i].get(a)!=[z,*v[:4],k] and IX[h,i]:continue
        F.append((a,k,nm,clock(b,v[2]+46),v[2]+46,(a in IX[h,i])))
    return F
for h,c,raw,_ in map(json.loads,sys.stdin):
    assert c==15000
    if not original:assert h in NET
    B={n.removeprefix('Contents/').lower():[i,base64.b64decode(x)] for i,n,x in raw}
    K0={}
    F={int(re.fullmatch(r'config-(\d+)-resolvedfeatures',n)[1]):[i,nodes(h,i,b,c)] for n,(i,b) in B.items() if re.fullmatch(r'config-(\d+)-resolvedfeatures',n)}
    for n,(i,b) in B.items():
        if n!='header2' and re.fullmatch(r'config-\d+-modelheader',n) is None:continue
        try:_,_,L,_=logs(b,c)
        except (AssertionError,ValueError,UnicodeError,IndexError,struct.error):continue
        K0[n]=(i,[(id,nm,r[4],r[0]) for id,nm,rr in L for r in rr if r[1]==0 and r[-1]=='Created' and EPOCH[0]<=r[4]<EPOCH[1]])
    for n,(i,b) in B.items():
        cfg=re.fullmatch(r'config-(\d+)',n)
        if cfg is None:continue
        C['ordinaryConfigs']+=1
        cfg=int(cfg[1]); Q=W.pop((h,i),[]) if original else []
        if original and not Q: continue
        objects=parse_objects(b,c)
        C['shortObjects']+=len(objects)
        if not original:
            Q=[(c,t[0],t[0]+30,len(b)) for a,t in objects.items() if t[0]+30 in objects]
        byend=defaultdict(list)
        for a,t in objects.items():byend[t[0]].append(a)
        folds=F.get(cfg,[None,[]])
        for cc,a,z,nbytes in Q:
            assert cc==c and len(b)==nbytes
            C['width30']+=1
            assert len(byend[a])==1 and z in objects
            l=byend[a][0]
            if original:
                for p,t in ((l,objects[l]),(z,objects[z])):
                    e=OLD[h[:8],i,p]
                    assert (e[5],e[8],e[9],e[10])==t and e[11]==list(struct.unpack_from('<3H',b,p))
            if b[a:a+12]!=bytes(12): C['prefixRefused']+=1;continue
            key=struct.unpack_from('<II',b,a+12)
            if not (0<key[0]<65536 and EPOCH[0]<=key[1]<EPOCH[1]):
                C['pairBoundsRefused']+=1;continue
            indexed=[x for x in folds[1] if x[1]==key[0]]
            names=[x for x in indexed if x[3]==key[1]]
            localheader=K0.get(f'config-{cfg}-modelheader')
            # Header2 can witness the creation but cannot make the stream active.
            header=localheader or K0.get('header2')
            created=[x for x in header[1] if (x[0],x[2])==key] if header else []
            both=[(x[0],y[3]) for x in indexed for y in created if x[2]==y[1]]
            shifts=[sum((x[1],x[3])==struct.unpack_from('<II',b,a+12+dd) for x in folds[1]) for dd in sh]
            hshifts=[sum((x[0],x[2])==struct.unpack_from('<II',b,a+12+dd) for x in header[1]) for dd in sh] if header else []
            C['rfPair']+=len(names)==1
            C['headerPair']+=len(created)==1
            C['jointName']+=len(both)==1
            C['rfIndexed']+=any(x[-1] for x in names)
            C['rfId']+=len(indexed)==1
            wrong=[j for j,rf in F.items() if j!=cfg and any((x[1],x[3])==key for x in rf[1])]
            row=dict(h=h,i=i,cfg=cfg,c=c,a=a,z=z,byteDigest=sha256(b).hexdigest(),
                     rfSlot=folds[0],sameSecondOtherRFIds=len({x[1] for x in folds[1] if x[3]==key[1] and x[1]!=key[0]}),
                     sameSecondOtherCreatedIds=len({x[0] for x in header[1] if x[2]==key[1] and x[0]!=key[0]}) if header else None,
                     externalFrameStarts=[l,z],externalFrameSourceDeclarations=[objects[l][2],objects[z][2]],exactRF=[x[0] for x in names],rfId=[x[0] for x in indexed],joint=both,
                     headerSlot=header[0] if header else None,sameNumberHeader=bool(localheader),
                     followingWordMatchesRFNode=sum(x[1]==struct.unpack_from('<I',b,a+20)[0] for x in folds[1]),
                     shiftedRF=shifts,shiftedHeader=hshifts,wrongNumericRF=wrong,
                     shiftedFence=[sum(t in objects for t in (l+d,z+d)) for d in sh])
            result.append(row)
            if original and len(names)==len(created)==len(both)==1 and not any(shifts+hshifts+row['shiftedFence']):
                assert all(a+20<=x or y<=a+12 for x,y in used[h,i])
                for off,label in ((12,'externalDocumentGap.savedFeatureIdLE32'),(16,'externalDocumentGap.savedFeatureSecondLE32')):
                    proposal.append([h,i,a+off,a+off+4,label,'outside',a,z,*K,row['byteDigest']])
if original:assert not W
print(json.dumps(dict(mode=M,counts=C,rows=sorted(result,key=lambda r:(r['h'],r['i'],r['a'])),proposal=sorted(proposal)),separators=(',',':'),sort_keys=True))
