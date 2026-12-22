import base64,gzip,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

S,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
r=rank.read_bytes()
assert sha256(r).hexdigest()==json.loads((S/'EXP2256/ledger.json').read_bytes())['rankSHA256']
R=[v for v in json.loads(r)['rows'] if v[5:7]==['copiedNamingLink.savedSecond','feature.name'] and v[8]=='Config-N-ResolvedFeatures']
assert len(R)==200 and sum(v[4]-v[3] for v in R)==39303
known=defaultdict(list)
for h,i,j,W in json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h[:8],i].extend((x,y) for x,y,*_ in W)
for n in (2186,2194,2198,2215,2236,2243,2250,2253):
    for h,i,x,y,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):
        known[h[:8],i].append((x,y))
if mode=='scope':
    print(json.dumps(dict(rows=R),separators=(',',':')))
    sys.exit()
W=defaultdict(list)
for h,i,c,a,z,l,r,n,k in R: W[h,i].append((c,a,z,n))
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
sys.path[:0]=[str(S/'EXP268'),str(S/'EXP203')]
from topology_naming_rows import naming,indexed_seconds,candidates2,clock
from feature_nodes import body,candidates,features_tag,xml

index=defaultdict(dict)
for h,i,a,z,_,_,_,e,ident,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    index[h,i][a]=(z,e,ident)

def literal(s):
    return struct.pack('<3H',0xffff,1,len(s))+s

P=literal(b'moRefPlaneParallelGeom_c')
Q=literal(b'moPlaneRef_w')
U=lambda b,p:struct.unpack_from('<H',b,p)[0]
short=lambda x:0x8000<=x<0xffff
C=Counter()
rows=[]
ERR=(AssertionError,ValueError,UnicodeError,IndexError,struct.error,ET.ParseError,zlib.error)

def keyword_pairs(b,n):
    if n.lower().endswith('__zlb'):
        if len(b)<32 or b[:16]!=bytes.fromhex('231dd571da8148a2a85898b21b89ef99'):return {}
        u,z=struct.unpack_from('<II',b,16)
        if z+32!=len(b) or any(b[-8:]) or not 0<u<128<<20:return {}
        d=zlib.decompressobj()
        b=d.decompress(b[24:24+z],u+1)
        if len(b)!=u or not d.eof or d.unused_data or d.unconsumed_tail:return {}
    return {(int(q.get('id')),q.get('Name')):(q.get('Type') or q.tag).lower()
            for q in xml(dict(data=b,type='KeyWords')) if q.get('id','').isdigit() and q.get('Name')}

def read_component(b,p,c):
    w=43 if c<=10000 else 67 if c==11000 else 75 if c==12000 else 79 if c<17000 else 83
    if p<0 or p+12+w>len(b) or not(short(U(b,p)) and short(U(b,p+2))):
        return
    if b[p+4:p+6]!=bytes((2,0)) or (w>=67 and b[p+47:p+63]!=b'\xff'*16):
        return
    q=p+4+w
    k,t=struct.unpack_from('<2I',b,q)
    if 0<k<100000 and 700000000<=t<=2200000000:return q,k,t

for h,c,streams in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    K={}
    for i,n,data in streams:
        if n.rsplit('/',1)[-1].lower() in ('keywords','keywords__zlb'):
            try:K.update(keyword_pairs(base64.b64decode(data,validate=True),n))
            except ERR:pass
    for i,n,data in streams:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+-ResolvedFeatures',n,re.I):continue
        w=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not w:continue
        b=base64.b64decode(data,validate=True)
        if mode=='net' and Q not in b:continue
        try:
            nodeTag=features_tag(b)
            features={p:(z,id0,k) for p,z,id0,k in candidates(b,nodeTag)}
            stamps=indexed_seconds(b,c,K)
        except ERR:
            features={};stamps={}
        ids=defaultdict(set)
        for k,s in K:
            if 'plane' in K[k,s]:ids[k].add(s)

        def has_right(z):
            if z not in features:return None
            e,k,_=features[z]
            try:d,_=body(b,e,len(b),c)
            except ERR:return None
            return (e,d[-2],k) if d else None

        def above(p,a,z):
            x=read_component(b,p,c)
            if x is None:
                C['componentGuardRefused']+=1
                return
            q,k,t=x
            if q+8>z:return
            got=ids[k]
            scoped=sorted(u for u,(v,ident,name) in features.items() if ident==k and name in got and u<p)
            exact=t in stamps.get(k,())
            typed=sorted((u,v,ident,name) for u,(v,ident,name) in features.items() if (ident,name) in K)
            clock_sources=[]
            for j,(u,v,ident,name) in enumerate(typed):
                if u not in scoped:continue
                stop=typed[j+1][0] if j+1<len(typed) else len(b)
                try:
                    op=list(candidates2(b,v,stop,c))
                    if len(op)==1 and clock(b,op[0][3]+46)==t:
                        clock_sources.append([u,op[0][3]+46])
                except ERR:pass
            if exact and not clock_sources:
                C['unlocatedSourceClock']+=1
            if mode=='original':
                assert all(q+8<=x or y<=q for x,y in known[h[:8],i])
            nearby=sum(read_component(b,p+j,c) is not None for j in (-4,-2,2,4))
            wrong=sum(t in v for j,v in stamps.items() if j!=k)
            C['typedComponent']+=1
            C['keywordPlane']+=bool(got)
            C['sameRFPlane']+=bool(scoped)
            C['exactStamp']+=exact
            C['shiftedComponent']+=nearby
            rows.append([h,i,c,a,z,p,q,k,bool(got),scoped,exact,nearby,wrong,sha256(b).hexdigest(),clock_sources])

        if mode=='net':
            for m in re.finditer(re.escape(P+Q),b):
                C['literalPair']+=1
                p=m.end()
                above(p,m.start(),len(b))
            continue
        for cc,a,z,length in w:
            assert cc==c and length==len(b)
            C['gaps']+=1
            for m in re.finditer(re.escape(P+Q),b[a:z]):
                C['literalPair']+=1
                p=a+m.end()
                if naming(b,a-16) is None or has_right(z)!=index[h,i].get(z) or has_right(z) is None:
                    C['failedOuterFence']+=1
                    continue
                if any(has_right(z+j) for j in (-4,-2,2,4)):
                    C['shiftedRight']+=1;continue
                assert all(p<=x or y<=a+m.start() for x,y in known[h[:8],i])
                above(p,a,z)
assert mode!='original' or not W
print(json.dumps(dict(counts=C,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
