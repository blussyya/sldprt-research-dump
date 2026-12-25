"""Audit the exact common metadata prefix in bounded clock-tail windows."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2629/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2630)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==29950 and nb==267765 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==439893 and digest(enc(remaining))=='24c6c2390e05c60a4680284ce97b100f64ab752905adc369ad43011a20c1e1b3'
    selected=[q for q in remaining if q[5:7]==['clockTail.secondEmptyCString','configuration.namedNode']]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='30bffed8c1d59881a8d1a03833b41c271c8ed481ce89865a6886eafe6ff8764c'
assert tuple(map(digest,P))==('2973d8dc033cf65e9151a27b1dd16b44069b72255e14dda5952badbdd9cce4c0','ddc9069f68a27035c54c35c2b5c1267a2bac6d0ace1ccb1077584c0b0a08599c')
assert digest(scope)=='b0aa0a0a64348a99005aa4e585a18f9a47e52a0c4957edae230d62706c4f2959'
raw=lzma.decompress(scope);assert digest(raw)=='32a8a213941c586adb8ab580437c7c344b602cb4951ab3107a2b669dad62d9f0'
R=json.loads(raw);assert len(R)==57 and sum(z-a for h,i,c,a,z,l,r,n in R)==20442
assert all(z-a>=104 and(l,r)==('clockTail.secondEmptyCString','configuration.namedNode')for h,i,c,a,z,l,r,n in R)
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==57
p=json.loads(prior);assert p['through']==2629 and p['offsetNamespaces']['extracted']==6356932 and p['offsetNamespaces']['cmgrOutside']==439893
assert p['counts']=={'cmgrPostStamp.exactPatternZeroBandUnknown':22880,'cmgrPostStamp.invariantZeroBandUnknown':124}
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']==dict(exactPrefix=57,files=3,prefixShiftTests=228,windowBytes=20442,windows=57)
assert N['counts']==dict(emptyFrames=623,exactPrefix=69,files=24,prefixShiftTests=276,shiftTests=2492,windowBytes=65468,windows=69)
assert len(O['rows'])==57 and len(N['rows'])==69 and O['widths']=={'112':1,'363':55,'365':1}
assert O['prefixNonzero']==N['prefixNonzero']==[34,35,66,67,98,99,100]
assert not any(O['prefixShifted'].values())and not any(N['prefixShifted'].values())
assert not O['shifted']and N['shifted']=={'-4':7,'-2':0,'2':0,'4':7}
assert len(O['fullPacketGroups'])==3 and len(N['fullPacketGroups'])==63
assert sum(len(r[7])for r in O['rows'])==0 and sum(len(r[7])for r in N['rows'])==623
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];used=set()
bands=[(0,34,'zero'),(34,36,'fixed'),(36,66,'zero'),(66,68,'fixed'),(68,98,'zero'),(98,101,'fixed'),(101,104,'zero')]
for h,i,c,n,hs,a,z,empty,ph in O['rows']:
    key=h,i,a,z;assert key in W and key not in used and W[key][:2]==(c,n)
    used.add(key)
    for x,y,k in bands:
        assert all((q in O['prefixNonzero'])==(k=='fixed')for q in range(x,y))
        label='clockTail.commonMetadataPrefixZeroBandUnknown'if k=='zero'else 'clockTail.commonMetadataPrefixFixedBytesUnknown'
        counts[label]+=y-x;delta[h,i].append([a+x,a+y,label,2630,'plain']);proposal.append([h,i,a+x,a+y,label,'outside',[a,z,hs,ph]])
assert used==set(W)and len(proposal)==399
assert counts=={'clockTail.commonMetadataPrefixZeroBandUnknown':5529,'clockTail.commonMetadataPrefixFixedBytesUnknown':399}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=5928;left['extracted']-=5928
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=23004
ledger=dict(p,through=2630,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+348,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2629/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2076/proof.json':'baa954fa9e4f82203e7ee4a9b3cddd9ccb8e94e0d808976f956c1b9c17d3cee4','CMgr remaining rank through EXP2629':'24c6c2390e05c60a4680284ce97b100f64ab752905adc369ad43011a20c1e1b3'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
