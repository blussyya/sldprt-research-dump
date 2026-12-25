"""Audit literal document-path pairs and prior short-pair disjointness."""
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
    P=[base64.b64decode(v)for v in d['proofs']];Q=[base64.b64decode(v)for v in d['shortProofs']]
    scope=base64.b64decode(d['scope'])
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2638/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')];Q=[(S/f'EXP2638/{m}.json.xz').read_bytes()for m in ('original','net')]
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2639)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==32760 and nb==299205 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==429876 and digest(enc(remaining))=='78b262b1dbc262c158880c3838a6f5a90fa7ec4bbbb8905362f051b6d1367334'
    J=collections.defaultdict(list)
    for h,i,c,n,hs,j,x,y,hits,pairs in json.loads(lzma.decompress(P[0]))['rows']:J[h,i].extend((s,z)for s,lead,a,b,q,z in pairs)
    selected=[q for q in remaining if any(q[3]<v and u<q[4]for u,v in J[q[0],q[1]])]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='622311d84b7eb4193b6434f1340341be59a1395ac5b74cb44b45b4da1032dc8a'
assert tuple(map(digest,P))==('d746a83defa05e99e421fafca8c9bfc2efb53f10f0084c2fb18a2a6e9da50669','04b3f204156266293f15774fa69b2b3d44bbe9cd6baf756e9d29f0f1b80abf4b')
assert tuple(map(digest,Q))==('c5f230ae3539999af43c3243b322d332f681475ce947b7bb199479d3c25a4ecb','6424eab23d8fed2aa91c866712e8d202885b17b086c0cf0e3ce291b5e868e01e')
assert digest(scope)=='85d0179a38269c30f60a3fb9374e05c226c510a79db7c2e89f0c095e4eef9628'
raw=lzma.decompress(scope);assert raw==b'[]' and digest(raw)=='4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945'
p=json.loads(prior);assert p['through']==2638 and p['offsetNamespaces']['extracted']==6325492 and p['offsetNamespaces']['cmgrOutside']==429876
assert sum(p['counts'].values())==2324
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"exactStringHits":173,"filesWithExactString":166,"literalFirstHandle":69,"literalSecondHandle":0,"multiplePairFiles":0,"pairShiftTests":276,"pathPairs":69,"sourceStrings":166,"uniquePairFiles":69}
assert N['counts']=={"exactStringHits":816,"filesWithExactString":756,"literalFirstHandle":376,"literalSecondHandle":0,"multiplePairFiles":0,"pairShiftTests":1504,"pathPairs":376,"sourceStrings":757,"uniquePairFiles":376}
assert not any(O['shifted'].values())and not any(N['shifted'].values())
assert len(O['rows'])==166 and len(N['rows'])==757
assert not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
for A,raw,n,m,k in zip((O,N),Q,(69,376),(19,319),(88,695)):
    B=json.loads(lzma.decompress(raw))
    assert {r[0]for r in A['rows']}=={r[0]for r in B['rows']}
    a={r[0]for r in A['rows']if r[-1]};b={r[0]for r in B['rows']if r[-1]}
    assert len(a)==n and len(b)==m and not a&b and len(a|b)==k
    assert all(len(r[-1])<=1 for r in A['rows'])and all(len(r[-1])<=1 for r in B['rows'])
    for h,i,c,nn,hs,j,x,y,hits,pairs in A['rows']:
        for s,t,u,v,w,z in pairs:
            assert t-s==19 and u-t==23 and v+2==w and [w,z]in hits
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=2324
ledger=dict(p,through=2639,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+58,priorOverlayMappedBytes=priorBytes,counts={},extractedDelta=[])
pins={'EXP2638/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2638/original.json.xz':digest(Q[0]),'EXP2638/net.json.xz':digest(Q[1]),'EXP2564/original.json.xz':'df3b346dbf29b9fe27efa4f1b729e6b4c7eced4de2b6f50492bb58bffc37d9c2','EXP2564/net.json.xz':'a4a571b533991a164d4d780cd38803468b13f79c7dd30472ce51fe4c1095486d','CMgr remaining rank through EXP2638':'78b262b1dbc262c158880c3838a6f5a90fa7ec4bbbb8905362f051b6d1367334'}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
