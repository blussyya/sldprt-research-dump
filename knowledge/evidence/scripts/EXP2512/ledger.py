from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import bisect,json,lzma,subprocess,sys

def digest(b):return sha256(b).hexdigest()
def ready(p):return json.loads(p.read_bytes())
S=Path(sys.argv[1]).resolve()
if sys.argv[2]=='--stdin':
    data=json.load(sys.stdin)
    import base64
    O,oldExtra,scope=(data[k]for k in ('original','ledger2509','scope'))
    N=json.loads(lzma.decompress(base64.b64decode(data['net'],validate=True)))
    previousRaw=data['ledgerRaw'].encode()
else:
    D=Path(sys.argv[2])
    O=ready(D/'original.json')
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    previousRaw=(S/'EXP2509/ledger.json').read_bytes()
    oldExtra=json.loads(previousRaw)
    scope=ready(D/'scope.json')
assert oldExtra==json.loads(previousRaw) and oldExtra['through']==2509
assert O['mode']=='original' and N['mode']=='net'
base=ready(S/'EXP2181/delta-and-ledger.json')['offsetNamespaces']
currentPath=S/'EXP2431/ledger.json';current=ready(currentPath)
rankBytes=subprocess.check_output(['python3','-B',str(S/'EXP2181/rank.py'),str(S)],timeout=180)
rankSha=digest(rankBytes);assert current['through']==2431 and current['rankSHA256']==rankSha
R=json.loads(rankBytes)['rows'];R0=defaultdict(list);families={}
for h,i,c,a,z,l,r,n,k in R:
    R0[h,i].append((a,z,c,k,l,r,n))
    if k=='Config-N-ResolvedFeatures' and (l,r)==('parameter.headerTailUnknown','parameterLeadIn.prefixWordsUnknown'):
        families[h,i,a,z]=(c,n)
assert len(families)==18 and sum(z-a for h,i,a,z in families)==25026
assert scope['hash']==rankSha and scope['rows']==[r for r in R if r[5:7]==['parameter.headerTailUnknown','parameterLeadIn.prefixWordsUnknown'] and r[8]=='Config-N-ResolvedFeatures']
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
assert O['counts']['guarded']==18 and len(O['rows'])==18
assert N['counts']['guarded']==251 and N['counts']['exactOriginalWidthGuarded']==19
assert all(not any(any(s)for s in r['shifted']) for r in O['rows']+N['rows'])
assert O['counts']['independentIndexTag']==O['counts']['independentLiteralTag']==0
rows=[];delta=defaultdict(list);counts=Counter()
for r in O['rows']:
    h,i,c,a,z,x=(r[k]for k in ('h','i','c','a','z','x'))
    assert families[h,i,a,z]==(c,r['n'])
    f='boundedParameterDisplay.'
    fs=[(r['strings'][0],r['strings'][-1],f+'fourCStrings'),
        (x-8,x,f+'fixedSentinels'),(x+20,x+28,f+'f64Unknown'),
        (x+36,x+44,f+'duplicateF64Unknown'),(x+70,x+142,f+'identityMatrix')]
    fs.extend((x+k,x+k+4,f+'emptyCString')for k in r['offsets'])
    fs.extend(((x+314,x+318,f+'firstBridgeMinusOneWordUnknown'),(x+318,x+326,f+'firstBridgeZeroWordsUnknown')))
    if c>=11000:
        fs.extend(((x+330,x+334,f+'secondBridgeLeadingZeroUnknown'),(x+334,x+338,f+'secondBridgeVariableWordUnknown'),
                   (x+338,x+370,f+'secondBridgeTrailingZeroWordsUnknown')))
    rel=r['releaseAt'];fs.append((rel,rel+4,'parameterRelease.savedRelease'))
    fs.sort();assert all(u[1]<=v[0] for u,v in zip(fs,fs[1:]))
    for lo,hi,label in fs:
        assert a<=lo<hi<=z and contains(h,i,lo,hi)=='Config-N-ResolvedFeatures'
        assert not any(lo<q and p<hi for p,q,_ in spent[h,i]),(h,i,lo,hi)
        spent[h,i].append((lo,hi,2512))
        rows.append([h,i,lo,hi,label,'outside',a,z,r['rfDigest']])
        delta[h,i].append([lo,hi,label,2512,'plain'])
        counts[label]+=hi-lo
assert sum(counts.values())==3514
for rr in delta.values():
    rr.sort();assert all(u[1]<=v[0]for u,v in zip(rr,rr[1:]))
old=oldExtra['offsetNamespaces'];left=dict(old)
assert(old['extracted'],old['resolvedFeatures'],old['ordinaryConfig'])==(6614494,3686886,780534)
left['extracted']-=sum(counts.values());left['resolvedFeatures']-=sum(counts.values())
ledger=dict(through=2512,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for (h,i),rr in sorted(delta.items())],
            rankSHA256=rankSha,priorLedgerSHA256=digest(previousRaw),counts=counts,
            priorOverlayMappedBytes=dict(used),priorOverlaySpanCount=2216)
mode=sys.argv[3]
result=sorted(rows) if mode=='proposal' else ledger if mode=='ledger' else pins if mode=='pins' else dict(proposal=sorted(rows),ledger=ledger,pins=pins)
assert mode in ('proposal','ledger','pins','both')
print(json.dumps(result,sort_keys=True,separators=(',',':')))
