"""Audit bounded opaque string pairs at rejected basename comparisons."""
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
    P=[base64.b64decode(v)for v in d['proofs']];Q=[base64.b64decode(v)for v in d['priorProofs']]
    scope=base64.b64decode(d['scope'])
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2642/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')];Q=[(S/f'EXP2642/{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'windows.json.xz').read_bytes()
    source=(S/'EXP2112/rank.py').read_text();p0=S/'EXP2112/rank.py'
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='Header2':")
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    ctx={'__name__':'__main__'};argv=sys.argv;sys.argv=['rank',str(S),'scope']
    try:exec(compile(source[:source.index("totals=Counter(")],str(p0),'exec'),ctx)
    finally:sys.argv=argv
    rank=ctx['raw'];assert digest(enc(rank))=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'
    keys={(h,i)for h,i,*_ in rank};spent=collections.defaultdict(list);count=nb=0
    def add(h,i,a,z,k):
        global count,nb
        count+=1;nb+=z-a
        if(h,i)in keys:spent[h,i].append([a,z,k])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2643)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==34135 and nb==303215 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==37836 and digest(enc(remaining))=='0ffcf17d38fba8ab6874bf23a9ea80d9bd015c6715dde383f0d00afb11b9c7af'
    J=collections.defaultdict(list)
    for h,i,c,n,hs,s,x,y,lo,z,e,form in json.loads(lzma.decompress(P[0]))['opaque']:J[h,i].append((s,e))
    selected=[q for q in remaining if any(q[3]<v and u<q[4]for u,v in J[q[0],q[1]])]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='cf5bbe7463687620838e494e434de94e782a2d5d7652e891fd2cee2ffab18d4b'
assert tuple(map(digest,P))==('88cb258e50134f87aeecc40256143caa37feb91d11879059d5f3b1cf9fce6b3a','80fcd15c73e670f480d3443a0093d7e6e4a404fb7be4f38aff21aadc34ac76f3')
assert tuple(map(digest,Q))==('9d14e7039fe8f7b65fa1e25aca587fa7ec078051e43bcb8c0ebd9bc244a0e242','0e3dd84826980e9f11b43531b716884c015d6430a263dfb51f27fac8d8347f16')
assert digest(scope)=='4500c92b4c14cba6d328638300bd46d84fab722ebf8064f9e9e64c4c45b9d62e'
raw=lzma.decompress(scope);assert digest(raw)=='b35189d071dc1918532cd70716dd5593b71a74ff0f186d2496f918577933c4f3'
R=json.loads(raw);assert len(R)==3
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n in R:W[h,i].append((a,z,c,n,l,r))
p=json.loads(prior);assert p['through']==2642 and p['offsetNamespaces']['extracted']==6321482 and p['offsetNamespaces']['header2Outside']==37836
assert sum(p['counts'].values())==992
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"classPairCandidates":12,"filesWithPairs":7,"literalClasses":56,"opaquePairs":4,"opaqueShiftTests":16,"pairs":8,"shiftTests":32,"typedReferences":883,"windowBytes":3393,"windows":7,"withPrePairName":7}
assert N['counts']=={"classPairCandidates":59,"filesWithPairs":26,"literalClasses":208,"opaquePairs":33,"opaqueShiftTests":132,"pairs":26,"shiftTests":104,"typedReferences":6482,"windowBytes":11883,"windows":26,"withPrePairName":26}
assert O['forms']==[[True,True,'030000',4]]and N['forms']==[[True,True,'030000',33]]
assert not any(O['opaqueShifted'].values())and not any(N['opaqueShifted'].values())
for A,b0,nt in zip((O,N),Q,(4,33)):
    B=json.loads(lzma.decompress(b0));assert A['rows']==B['rows']and A['refused']==B['refused']and len(A['opaque'])==nt
    assert {(h,i,c,s)for h,i,c,n,hs,s,x,y,lo,hi,e,form in A['opaque']}=={(h,i,c,s)for h,i,c,s,why in B['refused']}
assert not({r[0]for r in O['opaque']}&{r[0]for r in N['opaque']})
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
for h,i,c,n,hs,s,x,y,lo,hi,e,form in O['opaque']:
    assert s+4==x and x<y and y+2==lo and lo<hi and hi+3==e and form==[True,True,'030000']
    for u,v,k in ((s,s+2,'headerLongString.moExtObjectClassTagLocalMatchLE16'),(s+2,x,'headerLongString.moCStringHandleClassTagLocalMatchLE16'),(x,y,'headerLongString.intermediateOpaqueUnicodeCString'),(y,lo,'headerLongString.moCStringHandleClassTagLocalMatchLE16'),(lo,hi,'headerLongString.intermediateOpaqueUnicodeCString'),(hi,e,'headerLongString.intermediateTrailerPatternUnknown')):
        covers=[r for r in W[h,i]if r[0]<v and u<r[1]]
        assert len(covers)==1
        a,z,cc,nn,l,r=covers[0];assert a<=u<v<=z and(cc,nn)==(c,n)
        used.add((h,i,a,z));counts[k]+=v-u;delta[h,i].append([u,v,k,2643,'plain']);proposal.append([h,i,u,v,k,'outside',[s,x,y,lo,hi,hs]])
assert len(used)==3 and len(proposal)==24
assert counts=={'headerLongString.moExtObjectClassTagLocalMatchLE16':8,'headerLongString.moCStringHandleClassTagLocalMatchLE16':16,'headerLongString.intermediateOpaqueUnicodeCString':1042,'headerLongString.intermediateTrailerPatternUnknown':12}
left=dict(p['offsetNamespaces']);left['header2Outside']-=1078;left['extracted']-=1078
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['Header2']+=992
ledger=dict(p,through=2643,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+17,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2642/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2642/original.json.xz':digest(Q[0]),'EXP2642/net.json.xz':digest(Q[1]),'EXP2530/original.json.xz':'320ed2a2e7525dc9ede771ad66eac7ef3c18a341d1e7233661a98d8579440efa','EXP2530/net.json.xz':'eddba20664882f56a2fb6be0985977715def03039e56d4c17446b4473f378e19','Header2 remaining rank through EXP2642':'0ffcf17d38fba8ab6874bf23a9ea80d9bd015c6715dde383f0d00afb11b9c7af'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
