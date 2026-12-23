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
    lastRaw=d['ledger2519'].encode()
    topRaw=d['ledger2518'].encode()
    finalRaw=d['ledger2517'].encode()
    nextRaw=d['ledger2513'].encode()
    previousRaw=d['ledger2509'].encode()
    latestRaw=d['ledger2512'].encode()
else:
    D=Path(sys.argv[2])
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()));nextRaw=(S/'EXP2513/ledger.json').read_bytes()
    lastRaw=(S/'EXP2519/ledger.json').read_bytes()
    topRaw=(S/'EXP2518/ledger.json').read_bytes()
    finalRaw=(S/'EXP2517/ledger.json').read_bytes()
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
    if k=='Config-N' and (l,r)==('draftingStandard.framedNameCString','draftingExclusionList.prefixWordsUnknown'):
        families[h,i,a,z]=(c,n)
assert len(families)==149 and sum(z-a for h,i,a,z in families)==38785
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
final=json.loads(finalRaw)
assert final['through']==2517 and final['rankSHA256']==rankSha and final['priorLedgerSHA256']==digest(nextRaw)
for h,i,j,rr in final['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2517)
assert sum(used.values())==14311 and sum(len(v)for v in spent.values())==2610
pins['EXP2517/ledger.json']=digest(finalRaw)
top=json.loads(topRaw)
assert top['through']==2518 and top['rankSHA256']==rankSha and top['priorLedgerSHA256']==digest(finalRaw)
for h,i,j,rr in top['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2518)
assert sum(used.values())==22463 and sum(len(v)for v in spent.values())==3198
pins['EXP2518/ledger.json']=digest(topRaw)
last=json.loads(lastRaw)
assert last['through']==2519 and last['rankSHA256']==rankSha and last['priorLedgerSHA256']==digest(topRaw)
for h,i,j,rr in last['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2519)
assert sum(used.values())==24815 and sum(len(v)for v in spent.values())==3492
pins['EXP2519/ledger.json']=digest(lastRaw)
# The RF/Config rank predates the four EXP2181 declarations; they are already in base.
baseDelta=ready(S/'EXP2181/delta-and-ledger.json')['delta']
assert sum(len(rr)for h,i,j,rr in baseDelta)==4
for h,i,j,rr in baseDelta:
    assert j is None
    for a,z,*_ in rr:
        assert contains(h,i,a,z)=='Config-N-ResolvedFeatures'
        assert not any(a<v and u<z for u,v,_ in spent[h,i])
if sys.argv[2]!='--stdin':
    defraw=subprocess.check_output(['python3','-B',str(D/'rank_definition.py'),str(S),'rank'],timeout=180).rstrip(b'\n')
else:
    defraw=subprocess.check_output(['python3','-B','-c',d['rankScript'],str(S),'rank'],timeout=180).rstrip(b'\n')
ds=digest(defraw)
assert ds=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'
dr=json.loads(defraw)
assert sum(q[4]-q[3]for q in dr)==97031
definitions={}
for h,i,c,a,z,l,r,n,k in dr:
    assert k=='Definition' and (h,i) not in R0 and (h,i) not in spent
    if (l,r)==('definition.journalName','<end>'):
        definitions[h,i]=(c,a,z,n)
assert len(definitions)==209
assert O['counts']==dict(journal=209,matched=205,otherWidths=4,scope=205,shifted=0)
assert N['counts']==dict(journal=1000,matched=820,otherNonemptyWideTriple=1,otherWideTriple=120,otherWidths=180,scope=820,shifted=0)
rows=[];delta=defaultdict(list)
for h,i,c,lo,hi,b,sp,sh in O['rows']:
    assert definitions[h,i]==(c,lo,hi,hi) and sh==0
    assert sp==[[lo+j,lo+j+4]for j in (47,53,59)]
    for a,z in sp:
        assert lo<=a<z<=hi
        k='definitionJournalTail.emptyCString'
        rows.append([h,i,a,z,k,'outside',lo,hi,b])
        delta[h,i].append([a,z,k,2520,'plain'])
assert len(rows)==615
for rr in delta.values():
    assert all(u[1]<=v[0] for u,v in zip(rr,rr[1:]))
old=last['offsetNamespaces'];left=dict(old)
assert(old['extracted'],old['resolvedFeatures'],old['ordinaryConfig'])==(6599882,3683114,769694)
left['extracted']-=2460
left['definitionOutside']=97031-2460
ledger=dict(through=2520,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for (h,i),rr in sorted(delta.items())],
            rankSHA256=rankSha,definitionRankSHA256=ds,priorLedgerSHA256=digest(lastRaw),
            counts={'definitionJournalTail.emptyCString':2460},
            priorOverlayMappedBytes=dict(used),priorOverlaySpanCount=3492)
print(json.dumps(dict(proposal=sorted(rows),ledger=ledger,pins=pins),sort_keys=True,separators=(',',':')))
