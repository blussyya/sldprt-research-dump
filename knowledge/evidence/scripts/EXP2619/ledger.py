"""Audit post-log metadata interpretations without altering the extracted ledger."""
import sys,json,lzma,gzip,base64,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
R=(S/'EXP210/ranges.json.gz').read_bytes()
assert digest(R)=='1812ca6569cbe70910ecf6e5c1894023c8cce06289b9278155310fe5cf131eed'
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    P=[base64.b64decode(v)for v in d['proofs']]
    oldNet=base64.b64decode(d['oldNet'])
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2618/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    oldNet=(S/'EXP2618/net.json.xz').read_bytes()
assert digest(prior)=='06fb07db9c1eca2c38e22fc2f7bc4958e8d81f54d39ba8ad270c1563bab0e8df'
assert list(map(digest,P))==["3c6f0598cea7db5c96579c83eaac65bcba18728d58ad973a3ceb9b2ecf9f8c5b","a443d182196f75454e9b09a4736a4dd7fd914211f65666bcdec45fd65d9991af"]
assert digest(oldNet)=='983ae70e40b8e7cf1784d69be75ce44adc1035ee6a73ca75250060c01d3ab993'
O,N=[json.loads(lzma.decompress(x))for x in P]
p=json.loads(prior);assert p['through']==2618 and p['offsetNamespaces']['extracted']==6382376
known={};oldStamps={}
for h,i,rr in json.loads(gzip.decompress(R)):
    a,z,k=next(v for v in rr if v[2]=='afterLogWordsUnknown');assert z-a==8
    known[h,i]=a;oldStamps[h,i]={(a,z)for a,z,k in rr if k=='stampSeconds'}
assert len(known)==384
semantic=[];bytesBy=collections.Counter()
for mode,D,expected in zip(('original','net'),(O,N),(
     {'Header2':(214,202,193,172,3,0),'ModelHeader':(170,161,153,134,3,0)},
     {'Header2':(992,881,871,763,1,4),'ModelHeader':(354,312,309,275,0,2)})):
    seen=set()
    assert not any(D['shifted'].values())and all(n==0 for _,_,n in D['second'])
    by=collections.Counter();sources=collections.Counter()
    for h,i,c,kind,n,hs,a,W,logs,secondZero in D['rows']:
        assert not secondZero and (h,i)not in seen and a+8<=n and bool(logs)==('log'in W)
        seen.add((h,i));by[kind,'checked']+=1
        if mode=='original':
            assert known[h,i]==a and all(tuple(x)in oldStamps[h,i]for x in logs)
        if W:
            by[kind,'match']+=1
            for k in W:sources[kind,k]+=1
            if mode=='original':
                semantic.append([h,i,c,kind,a,a+4,'headerLog.afterLogWordsUnknown','headerLog.corroboratedPostLogUnixSecondsLE32',W,logs,hs]);bytesBy[kind]+=4
        assert all(0<=x<y<=a and y-x==4 for x,y in logs)
    for k,(n,m,h,l,cr,mod) in expected.items():
        assert (by[k,'checked'],by[k,'match'],sources[k,'history'],sources[k,'log'],sources[k,'xmlCreated'],sources[k,'xmlModified'])==(n,m,h,l,cr,mod)
        assert D['counts'][k+'Read']==n and D['counts'][k+'FirstMatch']==m and D['counts'][k+'ShiftTests']==4*m
    if mode=='original':assert seen==set(known)and not D['refused']
    else:assert len(D['refused'])==8 and all(r[3]=='Header2'for r in D['refused'])
old=json.loads(lzma.decompress(oldNet))
assert {(h,i,c,n,hs,a,tuple(sorted(W)))for h,i,c,n,hs,a,k,nc,W,logs in old['modernRows']}=={(h,i,c,n,hs,a,tuple(k for k in W if k in ('history','log')))for h,i,c,kind,n,hs,a,W,logs,zero in N['rows']if kind=='Header2'}
assert len(semantic)==363 and bytesBy=={'Header2':808,'ModelHeader':644}
mapped=dict(p['priorOverlayMappedBytes']);mapped['Header']+=sum(p['counts'].values());assert sum(p['counts'].values())==18
ledger=dict(p,through=2619,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[],priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(x[3])for x in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==28696
pins={'EXP2618/ledger.json':digest(prior),'EXP2618/net.json.xz':digest(oldNet),'EXP210/ranges.json.gz':digest(R)}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins,semanticRefinements=sorted(semantic)),sort_keys=True,separators=(',',':')))
