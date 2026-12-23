from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import bisect,json,lzma,subprocess,sys

def digest(b):return sha256(b).hexdigest()
def ready(p):return json.loads(p.read_bytes())
S=Path(sys.argv[1]).resolve()
if sys.argv[2]=='--stdin':
    import base64
    j=json.load(sys.stdin)
    O=json.loads(lzma.decompress(base64.b64decode(j['original'],validate=True)))
    N=json.loads(lzma.decompress(base64.b64decode(j['net'],validate=True)))
else:
    D=Path(sys.argv[2])
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
assert O['mode']=='original' and N['mode']=='net'
assert O['baselineSHA256']=='ecee445899bb43b395df031e2011732430cd337406a3cc4ec4ac66ac0f31fa0f'
assert N['baselineSHA256']=='5dccb1fc551f7dfdc5a7469a796f8cee763ee1a06ef5fbcbbeb5f787f2bde521'
base=ready(S/'EXP2181/delta-and-ledger.json')['offsetNamespaces']
currentPath=S/'EXP2431/ledger.json';current=ready(currentPath)
rankBytes=subprocess.check_output(['python3','-B',str(S/'EXP2181/rank.py'),str(S)],timeout=180)
rankSha=digest(rankBytes);assert current['through']==2431 and current['rankSHA256']==rankSha
R=json.loads(rankBytes)['rows'];R0=defaultdict(list);families={}
for h,i,c,a,z,l,r,n,k in R:
    R0[h,i].append((a,z,c,k,l,r,n))
    if k=='Config-N-ResolvedFeatures' and (l,r)==('copiedNamingLink.savedSecond','longParameterBlock.firstMarkerUnknown'):
        families[h,i,a,z]=(c,n)
assert len(families)==57 and sum(z-a for h,i,a,z in families)==28817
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
def hits(row):
    return row['ownTable'] and len(row['ownTable']['rowOffsets'])==1
assert len(N['rows'])==30 and all(hits(x)and not x['siblings']and not x['shifted']for x in N['rows'])
rows=[];delta=defaultdict(list);scope=set()
for v in O['rows']:
    if not hits(v):continue
    h,i,c=v['h'],v['i'],v['c'];a,z=v['offset'];lo,hi=v['gap']
    assert families[h,i,lo,hi][0]==c and z-a==4 and lo<a<z<hi
    assert contains(h,i,a,z)=='Config-N-ResolvedFeatures' and not v['shifted']
    assert not any(a<q and p<z for p,q,_ in spent[h,i])
    assert (h,i,a,z) not in scope;scope.add((h,i,a,z))
    assert len(v['rfDigest'])==64 and len(v['ownTable']['digest'])==64
    field='modernParameterLead.annotationViewMembershipIdLE32'
    rows.append([h,i,a,z,field,'outside',lo,hi,v['rfDigest'],v['viewId'],v['ownTable']])
    delta[h,i].append([a,z,field,2509,'plain'])
assert len(rows)==43 and sum(z-a for _,_,a,z,*_ in rows)==172
assert sum(bool(x['siblings'])for x in O['rows']if hits(x))==16
for rr in delta.values():
    rr.sort()
    assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
old=current['offsetNamespaces'];left=dict(old)
assert (old['extracted'],old['resolvedFeatures'],old['ordinaryConfig'])==(6614666,3687058,780534)
left['extracted']-=172;left['resolvedFeatures']-=172
ledger=dict(through=2509,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for (h,i),rr in sorted(delta.items())],
            rankSHA256=rankSha,priorLedgerSHA256=digest(currentPath.read_bytes()),
            priorOverlayMappedBytes=dict(used),priorOverlaySpanCount=sum(len(v)for v in spent.values()))
mode=sys.argv[3]
if mode=='proposal':
    print(json.dumps(sorted(rows),sort_keys=True,separators=(',',':')))
elif mode=='ledger':
    print(json.dumps(ledger,sort_keys=True,separators=(',',':')))
elif mode=='pins':
    print(json.dumps(pins,sort_keys=True,separators=(',',':')))
else:raise ValueError(mode)
