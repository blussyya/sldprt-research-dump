import base64,gzip,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

S,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
r=rank.read_bytes()
assert sha256(r).hexdigest()==json.loads((S/'EXP2283/ledger.json').read_bytes())['rankSHA256']
R=[v for v in json.loads(r)['rows'] if v[5:7]==['parameterDisplayTail.emptyCString','feature.name'] and v[8]=='Config-N-ResolvedFeatures']
assert len(R)==284 and sum(v[4]-v[3] for v in R)==45657
known=defaultdict(list)
for h,i,j,W in json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h[:8],i].extend((x,y) for x,y,*_ in W)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2280):
    for h,i,x,y,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):
        known[h[:8],i].append((x,y))
if mode=='scope':
    print(json.dumps(dict(rows=R),separators=(',',':')))
    sys.exit()
W=defaultdict(list)
for h,i,c,a,z,l,r,n,k in R: W[h,i].append((c,a,z,n))
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
sys.path[:0]=[str(S/'EXP268'),str(S/'EXP203')]
from feature_nodes import body,candidates,features_tag,clock

index=defaultdict(dict)
for h,i,a,z,_,_,_,e,ident,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    index[h,i][a]=(z,e,ident)

NAME=b'moCompFeature_c'
CL=struct.pack('<3H',0xffff,1,len(NAME))+NAME
HEAD=bytes.fromhex('fffeff00')
TERM=bytes.fromhex('00010000000100000000000000000000000200000000000000000000')
ERR=(AssertionError,ValueError,UnicodeError,IndexError,struct.error)
U16=lambda b,p:struct.unpack_from('<H',b,p)[0]
U32=lambda b,p:struct.unpack_from('<I',b,p)[0]
short=lambda v:0x8000<=v<0xffff
D=(-4,-2,2,4)
C=Counter()
result=[]

def read_component(b,p,w,z):
    e=p+2+w
    if p<0 or e+36>z or not short(U16(b,p)) or b[p+2:p+4]!=bytes((2,0)):
        return
    if b[p+2+43:p+2+59]!=bytes([255])*16 or b[e+8:e+36]!=TERM:
        return
    release,ident,t=struct.unpack_from('<3I',b,e-4)
    if not (0<release<=25000 and 0<ident<100000 and 700000000<=t<=2200000000):
        return
    return e-4,release,ident,t,e+36

for h,c,streams,latest,previous in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    if c<11000 and mode=='net':continue
    w=67 if c==11000 else 75 if c==12000 else 79 if c<17000 else 83
    for i,n,data in streams:
        b=base64.b64decode(data,validate=True)
        pending=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not pending:continue
        C['rfStreams']+=1
        if c<11000:
            assert all(cc==c and nn==len(b) for cc,a,z,nn in pending)
            C['originalWindows']+=len(pending)
            continue
        literals=[]
        for m in re.finditer(re.escape(CL),b):
            p=m.end()
            v=read_component(b,p,w,len(b))
            if v:literals.append((m.start(),p,*v))
        C['typedLiteralSources']+=len(literals)
        try:
            tag=features_tag(b)
            assert short(tag)
            typed={p:(e,k) for p,e,k,_ in candidates(b,tag)}
        except ERR:
            tag=None;typed={}
        def right(z):
            if z not in typed:return None
            e,k=typed[z]
            try:
                r,_=body(b,e,len(b),c)
                return (e,r[-2],k) if r else None
            except ERR:return None
        if mode=='net' and tag is not None:
            q=struct.pack('<H',tag)+HEAD[:3]
            for m in re.finditer(re.escape(HEAD+b'\x86\0'),b):
                a=m.end()-2
                if a+110>len(b) or U16(b,a+2) not in (0,56) or any(b[a+4:a+106]) or b[a+106:a+110]!=HEAD:continue
                ends=[y.start() for y in re.compile(re.escape(q)).finditer(b,a+110,min(len(b),a+622)) if right(y.start())]
                if len(ends)==1:pending.append((c,a,ends[0],len(b)))
                else:C['netNonuniqueRight']+=1
        for cc,a,z,nn in pending:
            assert cc==c and nn==len(b)
            C['originalWindows' if mode=='original' else 'netWindows']+=1
            if b[a-4:a]!=HEAD:continue
            ft=right(z)
            if ft is None or (mode=='original' and ft!=index[h,i].get(z)):continue
            if any(right(z+d) for d in D):continue
            C['framedWindows']+=1
            for m in re.finditer(b'(?='+re.escape(bytes([255])*16)+b')',b[a:z]):
                p=a+m.start()-45
                if p-2<a or not short(U16(b,p-2)):continue
                fit=read_component(b,p,w,z)
                if not fit:continue
                release,v,k,t,stop=fit
                C['framedComponents']+=1
                if mode=='original':
                    assert all(release+4<=x or y<=release for x,y in known[h[:8],i])
                earlier=[r for r in literals if r[-1]<=a]
                matches=[r for r in earlier if b[r[1]:r[-1]]==b[p:stop]]
                C['eligibleEarlierLiteralBodies']+=len(earlier)
                C['earlierFullCopies']+=len(matches)
                if len(matches)!=1:continue
                r=matches[0]
                if any(read_component(b,p+d,w,z) is not None for d in D):continue
                shifted=sum(b[p+d:stop+d]==b[r[1]:r[-1]] or b[p:stop]==b[r[1]+d:r[-1]+d] for d in D)
                C['shiftedCopies']+=shifted
                if shifted:continue
                ok=v==latest
                rec=dict(h=h,i=i,c=c,a=a,z=z,target=p,targetStop=stop,offset=release,
                         literal=r[0],source=r[1],sourceRelease=r[2],sourceStop=r[-1],
                         agreesSavedDirectory=v==c,agreesFinalHistory=ok,differentEarlierHistoryCodes=len(set(previous)-{latest}),olderCodeMatches=sum(u==v for u in set(previous)-{latest}),
                         shifted=shifted,bodyWidth=w,digest=sha256(b).hexdigest())
                C['historyFinalMatches']+=ok
                if mode=='original':
                    R0=[(x,e) for x,(e,y) in typed.items() if y==k and x<r[0] and index[h,i].get(x,[-1,-1,-1])[0]==e]
                    rec['featureIdCorroborations']=len(R0)
                    rec['exactFeatureClock']=0
                    for x,e in R0:
                        d,_=body(b,e,len(b),c)
                        if d:rec['exactFeatureClock']+=clock(b,d[2]+46)==t
                result.append(rec)
assert mode!='original' or not W
print(json.dumps(dict(counts=C,rows=sorted(result,key=lambda x:(x['h'],x['i'],x['offset']))),sort_keys=True,separators=(',',':')))
