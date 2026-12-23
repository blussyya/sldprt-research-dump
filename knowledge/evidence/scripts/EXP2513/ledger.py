from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import bisect,json,lzma,subprocess,sys

def digest(b):return sha256(b).hexdigest()
def ready(p):return json.loads(p.read_bytes())
S=Path(sys.argv[1]).resolve()
if sys.argv[2]=='--stdin':
    import base64
    d=json.load(sys.stdin)
    O=json.loads(lzma.decompress(base64.b64decode(d['original'],validate=True)))
    N={'counts':d['netCounts']}
    previousRaw=d['ledger2509'].encode()
    latestRaw=d['ledger2512'].encode()
else:
    D=Path(sys.argv[2])
    O=json.loads(lzma.decompress((D/'original-audit.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net-audit.json.xz').read_bytes()))
    previousRaw=(S/'EXP2509/ledger.json').read_bytes()
    latestRaw=(S/'EXP2512/ledger.json').read_bytes()
oldExtra=json.loads(previousRaw);latest=json.loads(latestRaw)
assert oldExtra['through']==2509 and latest['through']==2512
base=ready(S/'EXP2181/delta-and-ledger.json')['offsetNamespaces']
currentPath=S/'EXP2431/ledger.json';current=ready(currentPath)
rankBytes=subprocess.check_output(['python3','-B',str(S/'EXP2181/rank.py'),str(S)],timeout=180)
rankSha=digest(rankBytes);assert current['through']==2431 and current['rankSHA256']==rankSha
R=json.loads(rankBytes)['rows'];R0=defaultdict(list);families={}
for h,i,c,a,z,l,r,n,k in R:
    R0[h,i].append((a,z,c,k,l,r,n))
    if k=='Config-N' and (l,r)==('style.fontData','fontGapPacket.firstModeUnknown'):
        families[h,i,a,z]=(c,n)
assert len(families)==1422 and sum(z-a for h,i,a,z in families)==52074
scope=ready(S/'EXP2099/scope.json')['rows']
assert sorted(scope)==sorted(r for r in R if r[5:7]==['style.fontData','fontGapPacket.firstModeUnknown'] and r[8]=='Config-N')
for key,v in R0.items():
    v.sort()
    assert all(x[1]<=y[0] for x,y in zip(v,v[1:]))
def contains(h,i,a,z):
    rr=R0[h,i]
    j=bisect.bisect_right(rr,(a,1<<62))-1
    assert 0<=j<len(rr)
    lo,hi,c,k,l,r,n=rr[j]
    assert lo<=a<z<=hi<=n,(h,i,a,z,rr[j])
    return k
spent=defaultdict(list);used=Counter();pins={}
def remember(h,i,a,z,source):
    k=contains(h,i,a,z)
    assert not any(a<q and p<z for p,q,_ in spent[h,i]),(h,i,a,z,source)
    spent[h,i].append((a,z,source));used[k]+=z-a
def pin(p):
    pins[str(p.relative_to(S))]=digest(p.read_bytes())
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    p=S/f'EXP{n}'/'proposal.json';pin(p)
    for h,i,a,z,*_ in ready(p):remember(h,i,a,z,n)
ledgers=(2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431)
prior=None
for n in ledgers:
    p=S/f'EXP{n}'/'ledger.json';pin(p)
    j=ready(p);assert j['rankSHA256']==rankSha
    if prior is not None:assert j['priorLedgerSHA256']==prior
    prior=digest(p.read_bytes())
    for h,i,k,rr in j['extractedDelta']:
        assert k is None
        for a,z,*_ in rr:remember(h,i,a,z,n)
assert sum(used.values())==base['extracted']-current['offsetNamespaces']['extracted']==10031
assert used['Config-N-ResolvedFeatures']==base['resolvedFeatures']-current['offsetNamespaces']['resolvedFeatures']==6746
assert used['Config-N']==base['ordinaryConfig']-current['offsetNamespaces']['ordinaryConfig']==3285
pins['EXP2181/delta-and-ledger.json']=digest((S/'EXP2181/delta-and-ledger.json').read_bytes())
assert oldExtra['rankSHA256']==rankSha and oldExtra['priorLedgerSHA256']==digest(currentPath.read_bytes())
for h,i,j,rr in oldExtra['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2509)
assert sum(used.values())==10203 and len([w for v in spent.values() for w in v])==2216
pins['EXP2509/ledger.json']=digest(previousRaw)
assert latest['rankSHA256']==rankSha and latest['priorLedgerSHA256']==digest(previousRaw)
for h,i,j,rr in latest['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2512)
assert sum(used.values())==13717 and sum(len(v)for v in spent.values())==2550
pins['EXP2512/ledger.json']=digest(latestRaw)
assert O['counts']==dict(configuredWidth120=3,configuredWidth132=3,configuredWidth136=50,matchedWidth120=3,matchedWidth132=3,matchedWidth136=50,otherWidth=1366,otherWidthOneUnitStrings=0,scope=1422)
assert N['counts']==dict(configuredWidth120=61,configuredWidth132=74,configuredWidth136=573,matchedWidth120=61,matchedWidth132=74,matchedWidth136=573,otherWidth=14156,otherWidthOneUnitStrings=0,scope=14864)
rows=[];delta=defaultdict(list);counts=Counter()
for h,i,c,lo,hi,a,z,b in O['rows']:
    assert families[h,i,lo,hi][0]==c and z-a==6 and a-lo=={120:60,132:60,136:64}[hi-lo]
    assert contains(h,i,a,z)=='Config-N' and not any(a<q and p<z for p,q,_ in spent[h,i])
    spent[h,i].append((a,z,2513))
    label='fontGapPacket.countedUnicodeUnknown'
    rows.append([h,i,a,z,label,'outside',lo,hi,b])
    delta[h,i].append([a,z,label,2513,'plain'])
    counts[label]+=z-a
assert len(rows)==56 and sum(counts.values())==336
for rr in delta.values():
    rr.sort();assert all(u[1]<=v[0]for u,v in zip(rr,rr[1:]))
old=latest['offsetNamespaces'];left=dict(old)
assert(old['extracted'],old['resolvedFeatures'],old['ordinaryConfig'])==(6610980,3683372,780534)
left['extracted']-=336;left['ordinaryConfig']-=336
ledger=dict(through=2513,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for (h,i),rr in sorted(delta.items())],
            rankSHA256=rankSha,priorLedgerSHA256=digest(latestRaw),counts=counts,
            priorOverlayMappedBytes=dict(used),priorOverlaySpanCount=2550)
mode=sys.argv[3]
result=sorted(rows) if mode=='proposal' else ledger if mode=='ledger' else pins if mode=='pins' else dict(proposal=sorted(rows),ledger=ledger,pins=pins)
assert mode in ('proposal','ledger','pins','both')
print(json.dumps(result,sort_keys=True,separators=(',',':')))
