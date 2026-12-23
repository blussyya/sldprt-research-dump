from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import bisect,json,subprocess,sys

def digest(b):return sha256(b).hexdigest()
def ready(p):return json.loads(p.read_bytes())
S=Path(sys.argv[1]).resolve()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    N=d['net']; O=d['original']; nextRaw=d['ledger2513'].encode()
    previousRaw=d['ledger2509'].encode()
    latestRaw=d['ledger2512'].encode()
else:
    D=Path(sys.argv[2])
    O=ready(D/'original.json')
    N=ready(D/'net.json');nextRaw=(S/'EXP2513/ledger.json').read_bytes()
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
    if k=='Config-N-ResolvedFeatures' and (l,r)==('parameter.headerTailUnknown','parameter.nameNode'):
        families[h,i,a,z]=(c,n)
assert len(families)==280 and sum(z-a for h,i,a,z in families)==29841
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
new=json.loads(nextRaw)
assert new['through']==2513 and new['rankSHA256']==rankSha and new['priorLedgerSHA256']==digest(latestRaw)
for h,i,j,rr in new['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2513)
assert sum(used.values())==14053 and sum(len(v)for v in spent.values())==2606
pins['EXP2513/ledger.json']=digest(nextRaw)
assert O['counts']==dict(body=2,bounded=2,literal=2,modeNonzero=1,nonzeroFirstOrSecond=1,shifted=0,streams=21)
assert N['counts']==dict(body=45,bounded=31,literal=89,modeNonzero=0,nonzeroFirstOrSecond=0,shifted=0,streams=961)
rows=[];delta=defaultdict(list);counts=Counter()
for h,i,c,t,tb,end,z,b,_,_ in O['rows']:
    lo=t-9
    assert families[h,i,lo,z][0]==c and tb-t==22 and end-tb==107 and z-tb==207
    for a,q,label in [(t,tb,'toleranceGap.literalClass'),(tb,end,'toleranceGap.boundedPayloadUnknown')]:
        assert contains(h,i,a,q)=='Config-N-ResolvedFeatures'
        assert not any(a<v and u<q for u,v,_ in spent[h,i])
        rows.append([h,i,a,q,label,'outside',lo,z,b])
        delta[h,i].append([a,q,label,2517,'plain'])
        counts[label]+=q-a
assert len(rows)==4 and sum(counts.values())==258
for rr in delta.values():
    rr.sort();assert all(u[1]<=v[0]for u,v in zip(rr,rr[1:]))
old=new['offsetNamespaces'];left=dict(old)
assert(old['extracted'],old['resolvedFeatures'],old['ordinaryConfig'])==(6610644,3683372,780198)
left['extracted']-=258;left['resolvedFeatures']-=258
ledger=dict(through=2517,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for (h,i),rr in sorted(delta.items())],
            rankSHA256=rankSha,priorLedgerSHA256=digest(nextRaw),counts=counts,
            priorOverlayMappedBytes=dict(used),priorOverlaySpanCount=2606)
print(json.dumps(dict(proposal=sorted(rows),ledger=ledger,pins=pins),sort_keys=True,separators=(',',':')))
