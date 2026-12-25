"""Audit the exact repeated bridge-prefix framing after checked opaque strings."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2633/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'windows.json.xz').read_bytes()
    source=(S/'EXP2112/rank.py').read_text();p0=S/'EXP2112/rank.py'
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='CusProps':")
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    ctx={'__name__':'__main__'};argv=sys.argv;sys.argv=['rank',str(S),'scope']
    try:exec(compile(source[:source.index("totals=Counter(")],str(p0),'exec'),ctx)
    finally:sys.argv=argv
    rank=ctx['raw'];assert digest(enc(rank))=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
    keys={(h,i)for h,i,*_ in rank};spent=collections.defaultdict(list);count=nb=0
    def add(h,i,a,z,k):
        global count,nb
        count+=1;nb+=z-a
        if(h,i)in keys:spent[h,i].append([a,z,k])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2634)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==31803 and nb==293918 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==7970 and digest(enc(remaining))=='6f6cc1ea6e7be1e7be4a6aad34c0fec09678da17debfd51dc6295a3defbf1e83'
    selected=[q for q in remaining if(q[5],q[6])in(('cusProps.guardedNameGapOpaqueUnicodeCString','cusProps.guardedNameLeadWordUnknownLE32'),('cusProps.boundedPreLiteralOpaqueUnicodeCString','cusProps.literalClassDeclaration'))]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='d1c70a5e5ce20f2f142940f631943794f12cb76ad5df911a3bb169ae099685d7'
assert tuple(map(digest,P))==('02169eef262d5f7fc21e3da48d9d5fc30bde9ff1fee0c6170b6d0df438d202b7','81478d36157a6d1e09e69a26b3eab3413e0049665c2ecaf1b2add8431d08888c')
assert digest(scope)=='6f083fb70498f53117dc90e0b32bf74ba5ab3a36700027c1a947ebd917efc146'
raw=lzma.decompress(scope);assert digest(raw)=='cf364e28b0a4c5b03f3b4cae08a76936366410a8fc1850441e734de041f9b704'
R=json.loads(raw);assert len(R)==75 and sum(z-a for h,i,c,a,z,l,r,n in R)==2534
W={(h,i,a):(c,z,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==75
assert collections.Counter((l,r)for h,i,c,a,z,l,r,n in R)=={('cusProps.guardedNameGapOpaqueUnicodeCString','cusProps.guardedNameLeadWordUnknownLE32'):57,('cusProps.boundedPreLiteralOpaqueUnicodeCString','cusProps.literalClassDeclaration'):18}
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={'2600Eligible':57,'2600ExactPattern':41,'2600Frames':57,'2600ShiftTests':164,'2625Eligible':55,'2625ExactPattern':50,'2625Frames':55,'2625ShiftTests':200}
assert N['counts']=={'2600Eligible':1854,'2600ExactPattern':1733,'2600ExcludedPhysicalLiteral':73,'2600Frames':1927,'2600ShiftTests':6932,'2625Eligible':98,'2625ExactPattern':80,'2625Frames':98,'2625ShiftTests':320}
assert len(O['rows'])==91 and len(N['rows'])==1813 and len(O['refused'])==21 and len(N['refused'])==139
assert not any(n for g,s,n in O['shifted']+N['shifted'])
p=json.loads(prior);assert p['through']==2633 and p['offsetNamespaces']['extracted']==6330779 and p['offsetNamespaces']['cusPropsOutside']==7970
assert sum(p['counts'].values())==6642
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];used=set();by=collections.Counter();k='cusProps.checkedBridgePrefixPatternUnknown'
for h,i,c,n,hs,source,a,z,x,y in O['rows']:
    assert y-x==12 and a<x<y<=z
    key=h,i,x
    if key not in W:continue
    cc,stop,nn,l,r=W[key]
    if y>stop:continue
    assert key not in used and(cc,nn)==(c,n)and source==({'cusProps.guardedNameGapOpaqueUnicodeCString':2600,'cusProps.boundedPreLiteralOpaqueUnicodeCString':2625}[l])
    assert stop==z
    used.add(key);by[source]+=1;counts[k]+=12
    delta[h,i].append([x,y,k,2634,'plain']);proposal.append([h,i,x,y,k,'outside',[source,a,z,hs]])
assert by=={2600:41,2625:13}and len(proposal)==54 and counts=={k:648}
left=dict(p['offsetNamespaces']);left['cusPropsOutside']-=648;left['extracted']-=648
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CusProps']+=6642
ledger=dict(p,through=2634,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+340,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2633/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2600/original.json.xz':'55bbcab9d8a52bdb77a5f0b44351ba0f59f31c3fd6a2f1dee9adeb9e2a499e46','EXP2600/net.json.xz':'99b633f75a470b30bc7190b59f9ebdd83e15a9a6090cbc9ced89a2ff675e77c0','EXP2625/original.json.xz':'62e3528d1aad487ac67650b57e499e090a3c3662e9591ba8cd83f315a71c3e06','EXP2625/net.json.xz':'e33d39cc8fbc512364beaa0aef5fe997012908af9c61c37589c7f6fb71feb120','CusProps remaining rank through EXP2633':'6f6cc1ea6e7be1e7be4a6aad34c0fec09678da17debfd51dc6295a3defbf1e83'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
