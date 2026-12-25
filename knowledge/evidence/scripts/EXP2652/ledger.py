"""Audit bounded CMgr document-pair interstitial metadata."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2651/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2652)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==36482 and nb==327525 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==406827 and digest(enc(remaining))=='6060200280c8139d9b984dd6247e5e5653f57c99f99feabbb2f90a2187f8830e'
    hits={(h,i,end,s1)for h,i,c,n,hs,s,end,s1,fields in json.loads(lzma.decompress(P[0]))['rows']}
    selected=[q for q in remaining if(q[0],q[1],q[3],q[4])in hits and q[5]=='cmgrExternalCopy.releaseDependentEmptyCString'and q[6]=='cmgrExternalCopy.pairedHighTagBitsUnknown']
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='3c3c402f326d1b62a349c7e69bdafc3e2fa8af16cd74cd9f6feea96ac03de6ff'
assert tuple(map(digest,P))==('439a47d2e1af5c26115a4fcbc3950e8c5349faf4f5084a121e684a36cc1a09c7','e671dc5146d55319fbfabd072921d0711a6d8f0dbdbc71d394fc9941322065bb')
assert digest(scope)=='bf35c2d3e8f553522e23fa3ea3855d300cf061a7ce3aa8d5827ea40a29698713'
raw=lzma.decompress(scope);assert digest(raw)=='033898b6250753db7bf7d915dd8e154947117dfa91b2d2e91fc205a9d6f20902'
R=json.loads(raw);assert len(R)==31 and sum(r[4]-r[3]for r in R)==1369
W={(h,i,a,z):(c,n)for h,i,c,a,z,l,r,n in R};assert len(W)==31
p=json.loads(prior);assert p['through']==2651 and p['offsetNamespaces']['extracted']==6297172 and p['offsetNamespaces']['cmgrOutside']==406827
assert sum(p['counts'].values())==1040
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"adjacentRuns":49,"countedStringBytes":338,"countedStrings":31,"selectedPairs":31,"shiftTests":124,"terminalFixedBytes":31,"zeroBandBytes":650}
assert N['counts']=={"adjacentRuns":1574,"countedStringBytes":3444,"countedStrings":233,"selectedPairs":233,"shiftTests":932,"terminalFixedBytes":233,"zeroBandBytes":4368}
assert O['bySaveCode']==[[12000,49,4],[13000,49,5],[15000,40,10],[18000,44,12]]
assert N['bySaveCode']==[[9000,49,34],[10000,49,36],[11000,49,56],[12000,49,6],[13000,49,26],[14000,40,39],[15000,40,22],[16000,40,8],[17000,44,6]]
assert len(O['rows'])==31 and len(N['rows'])==233 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert not any(r[-1]for r in O['shifted']+N['shifted'])
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
for h,i,c,n,hs,s,end,s1,fields in O['rows']:
    key=h,i,end,s1;assert key in W and key not in used and W[key]==(c,n)
    used.add(key);last=end
    for x,y,k in fields:
        assert last<=x<y<=s1
        last=y;k='cmgrExternalCopy.interPair'+k[0].upper()+k[1:]
        counts[k]+=y-x;delta[h,i].append([x,y,k,2652,'plain']);proposal.append([h,i,x,y,k,'outside',[s,end,s1,hs]])
assert len(used)==31 and len(proposal)==198 and counts=={'cmgrExternalCopy.interPairFixedZeroBand':650,'cmgrExternalCopy.interPairCountedStringUnknown':338,'cmgrExternalCopy.interPairFixedTerminalByteUnknown':31}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=1019;left['extracted']-=1019
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=1040
ledger=dict(p,through=2652,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+260,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2651/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP186/atlas.json.xz uncompressed':'a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c','CMgr remaining rank through EXP2651':'6060200280c8139d9b984dd6247e5e5653f57c99f99feabbb2f90a2187f8830e'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
