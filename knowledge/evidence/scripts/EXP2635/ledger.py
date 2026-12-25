"""Audit bounded class-tag and CString framing after checked bridge prefixes."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2634/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2635)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==31857 and nb==294566 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==7322 and digest(enc(remaining))=='afd136adf901b013487ade775c8b50df15d3191e2227c4601155ff89245093f9'
    selected=[q for q in remaining if q[5]=='cusProps.checkedBridgePrefixPatternUnknown' and q[6]in('cusProps.guardedNameLeadWordUnknownLE32','cusProps.literalClassDeclaration')]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='45af483730000bc5deb786ded946cc2fafe9eff80fdff66dda03f606f037ef9c'
assert tuple(map(digest,P))==('752c090e7c74f3cd26a68c6e5bf10a6630d95e0f30b954bd3db366f6e1f4ed29','48e81d763fa6c5648b8f5997e615cdf04f08343343d3d5e5b146ff4559142167')
assert digest(scope)=='6938d4ce0b77aa0ddbd2912f5705f7dc0075808e19f13d3414a3e7d55ad73d22'
raw=lzma.decompress(scope);assert digest(raw)=='b256344783eaeecfba448f1f8aa172f827a52f7c7f849a0fe52b8040085a12fc'
R=json.loads(raw);assert len(R)==54 and sum(q[4]-q[3]for q in R)==1506
W={(h,i,a):(c,z,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==54
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"2600FixedTagUnknown":38,"2600Frames":41,"2600LocalTag":3,"2625FixedTagUnknown":1,"2625Frames":50,"2625LocalTag":23,"stringShiftTests":116,"tagShiftTests":260,"terminalShiftTests":104}
assert N['counts']=={"2600FixedTagUnknown":312,"2600Frames":1733,"2600LocalTag":1395,"2625FixedTagUnknown":9,"2625Frames":80,"2625LocalTag":54,"stringShiftTests":4876,"tagShiftTests":7080,"terminalShiftTests":68}
assert len(O['rows'])==91 and len(N['rows'])==1787 and not O['refused'] and len(N['refused'])==26
assert not any(O['shifted'].values())and not any(N['shifted'].values())
p=json.loads(prior);assert p['through']==2634 and p['offsetNamespaces']['extracted']==6330131 and p['offsetNamespaces']['cusPropsOutside']==7322
assert sum(p['counts'].values())==648
labels={
 'localTag':'cusProps.advancedPropertyLocalClassTagLE16',
 'fixedTagUnknown':'cusProps.bridgeFixedClassTagBitsUnknown',
 'zeroLead':'cusProps.bridgeZeroLeadWordUnknown',
 'oneLead':'cusProps.bridgeOneLeadWordUnknown',
 'unresolvedTag':'cusProps.bridgeUnresolvedHighTagBitsLE16',
 'opaqueCString':'cusProps.bridgeOpaqueUnicodeCString',
 'terminalZero':'cusProps.bridgeTerminalZeroWordUnknown'
}
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];used=set();by=collections.Counter()
for h,i,c,n,hs,source,a,z,x,y,ranges in O['rows']:
    assert y-x==12 and a<x<y<z
    key=h,i,y
    if key not in W:continue
    cc,stop,nn,l,r=W[key]
    assert key not in used and(cc,nn,stop)==(c,n,z)and l=='cusProps.checkedBridgePrefixPatternUnknown' and r==('cusProps.guardedNameLeadWordUnknownLE32'if source==2600 else 'cusProps.literalClassDeclaration')
    used.add(key);by[source]+=1
    prev=y
    for u,v,k in ranges:
        assert u==prev and u<v<=z
        prev=v;label=labels[k];counts[label]+=v-u
        delta[h,i].append([u,v,label,2635,'plain']);proposal.append([h,i,u,v,label,'outside',[source,a,z,hs]])
assert len(used)==54
left=dict(p['offsetNamespaces']);added=sum(counts.values());left['cusPropsOutside']-=added;left['extracted']-=added
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CusProps']+=648
ledger=dict(p,through=2635,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+54,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2634/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2634/original.json.xz':'02169eef262d5f7fc21e3da48d9d5fc30bde9ff1fee0c6170b6d0df438d202b7','EXP2634/net.json.xz':'81478d36157a6d1e09e69a26b3eab3413e0049665c2ecaf1b2add8431d08888c','EXP2539/original.json.xz':'5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578','EXP2539/net.json.xz':'f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925','CusProps remaining rank through EXP2634':'afd136adf901b013487ade775c8b50df15d3191e2227c4601155ff89245093f9'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
