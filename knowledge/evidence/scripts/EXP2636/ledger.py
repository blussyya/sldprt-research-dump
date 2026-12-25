"""Audit width-matched zero bands before checked CMgr named nodes."""
import sys,json,lzma,base64,collections,subprocess
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
def enc(x):return json.dumps(x,separators=(',',':')).encode()
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    P=[base64.b64decode(v)for v in d['proofs']]
    scope=base64.b64decode(d['scope'])
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2635/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'windows.json.xz').read_bytes()
    source=(S/'EXP2112/rank.py').read_text();p0=S/'EXP2112/rank.py'
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='CMgr':")
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    ctx={'__name__':'__main__'};argv=sys.argv;sys.argv=['rank',str(S),'scope']
    try:exec(compile(source[:source.index("totals=Counter(")],str(p0),'exec'),ctx)
    finally:sys.argv=argv
    rank=ctx['raw'];assert digest(enc(rank))=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'
    keys={(h,i)for h,i,*_ in rank};spent=collections.defaultdict(list);count=nb=0
    def add(h,i,a,z,k):
        global count,nb
        count+=1;nb+=z-a
        if(h,i)in keys:spent[h,i].append([a,z,k])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2636)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==32005 and nb==295116 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==433965 and digest(enc(remaining))=='900ef5d2696feac7b6bc85049aa4b25d7a704fd22b98888fa1e710717900d8de'
    selected=[q for q in remaining if(q[5],q[6])in(('cmgrTail.earlierExactFiletimeCopy','configuration.namedNode'),('cmgrRootWithoutClock.emptyUnicodeCString','configuration.namedNode'))]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='10598aaa8713866fb65819c1b600a1b355785d3863b546993c4416eec330fac7'
assert tuple(map(digest,P))==('2f62a8cc21b51ac534308ac94a4b66cb8dabeea53ba66370c2e376f652fea23c','06549f20ec0d1c6d749d530cf88ffcafcb5e024e1d459f18195203ad0bb5f897')
assert digest(scope)=='60c2d768f92e5f2a83036c9bcc956822f77c8956ffa21e9fdde5c604f7cb6beb'
raw=lzma.decompress(scope);assert digest(raw)=='6a9e75c1f9b084fd275feebb9fe47cdb6baa720302bf1d02644cdee2675fdf48'
R=json.loads(raw);assert len(R)==207 and sum(z-a for h,i,c,a,z,l,r,n in R)==3308
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==207
p=json.loads(prior);assert p['through']==2635 and p['offsetNamespaces']['extracted']==6329581 and p['offsetNamespaces']['cmgrOutside']==433965
assert sum(p['counts'].values())==550
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={'clockCopy':178,'rootNoClock':29}and N['counts']=={'clockCopy':883,'rootNoClock':56}
assert len(O['rows'])==207 and len(N['rows'])==939
assert not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert O['shifted']==[["clockCopy",2,-4,0],["clockCopy",2,-2,0],["clockCopy",2,2,0],["clockCopy",2,4,34],["clockCopy",6,-4,0],["clockCopy",6,-2,0],["clockCopy",6,2,0],["clockCopy",6,4,3],["clockCopy",10,-4,1],["clockCopy",10,-2,0],["clockCopy",10,2,0],["clockCopy",10,4,0],["rootNoClock",56,-4,0],["rootNoClock",56,-2,0],["rootNoClock",56,2,0],["rootNoClock",56,4,0],["rootNoClock",60,-4,0],["rootNoClock",60,-2,0],["rootNoClock",60,2,0],["rootNoClock",60,4,0],["rootNoClock",64,-4,0],["rootNoClock",64,-2,0],["rootNoClock",64,2,0],["rootNoClock",64,4,0]]
assert N['shifted']==[["clockCopy",2,-4,2],["clockCopy",2,-2,0],["clockCopy",2,2,0],["clockCopy",2,4,463],["clockCopy",6,-4,0],["clockCopy",6,-2,0],["clockCopy",6,2,0],["clockCopy",6,4,96],["clockCopy",10,-4,0],["clockCopy",10,-2,0],["clockCopy",10,2,0],["clockCopy",10,4,0],["rootNoClock",56,-4,0],["rootNoClock",56,-2,0],["rootNoClock",56,2,0],["rootNoClock",56,4,0],["rootNoClock",60,-4,0],["rootNoClock",60,-2,0],["rootNoClock",60,2,0],["rootNoClock",60,4,0],["rootNoClock",64,-4,0],["rootNoClock",64,-2,0],["rootNoClock",64,2,0],["rootNoClock",64,4,0]]
groups=collections.defaultdict(set)
for k,n,dd,zeros in N['groups']:
    groups[k,n]=set(x for a,z in zeros for x in range(a,z))
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];used=set()
labels={'clockCopy':'cmgrTail.checkedClockCopySuffixZeroBandUnknown','rootNoClock':'cmgrRootWithoutClock.checkedNamedNodePrefixZeroBandUnknown'}
for h,i,c,n,hs,kind,a,z,ph,fields in O['rows']:
    key=h,i,a,z;assert key in W and key not in used and W[key][:2]==(c,n)
    assert W[key][2:]==(('cmgrTail.earlierExactFiletimeCopy','configuration.namedNode')if kind=='clockCopy'else('cmgrRootWithoutClock.emptyUnicodeCString','configuration.namedNode'))
    used.add(key);k=labels[kind];last=0
    for x,y in fields:
        assert last<=x<y<=z-a and set(range(x,y))<=groups[kind,z-a]
        last=y
        counts[k]+=y-x;delta[h,i].append([a+x,a+y,k,2636,'plain']);proposal.append([h,i,a+x,a+y,k,'outside',[a,z,hs,ph]])
assert used==set(W)
left=dict(p['offsetNamespaces']);added=sum(counts.values());left['cmgrOutside']-=added;left['extracted']-=added
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CusProps']+=550
ledger=dict(p,through=2636,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+148,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2635/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2558/original.json.xz':O['sourceRootSHA256'],'EXP2558/net.json.xz':N['sourceRootSHA256'],'EXP1166/original-cmgr-clocks.json.xz':O['sourceClockSHA256'],'EXP1166/net-cmgr-clocks.json.xz':N['sourceClockSHA256'],'CMgr remaining rank through EXP2635':'900ef5d2696feac7b6bc85049aa4b25d7a704fd22b98888fa1e710717900d8de'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
