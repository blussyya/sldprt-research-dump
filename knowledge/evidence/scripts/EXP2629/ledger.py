"""Audit the invariant and exact-pattern zero bands in the bounded post-stamp metadata packet."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2628/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2629)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==29602 and nb==244761 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==462897 and digest(enc(remaining))=='80819fadba41da4405e6b922a01b5ffa549ea2c9ba67d743fb915d5f360c1833'
    selected=[q for q in remaining if q[5]=='cmgrHeaderCopy.configurationStamp'and q[6]in('cmgrClockGraph.firstEmptyCString','clockTail.firstEmptyCString')and q[4]-q[3]==144]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='88c8e7cf42e7f1cdaedf0fbb21f61da6c8979e031beb9c50322d604d1a1949c1'
assert tuple(map(digest,P))==('baf01492ab3d35ad4a14a6d6f22cc047badabbb8eee11343996ca2231fa174ac','112bec9c664c9ee83f1e669782571b00baa4085ae3e4b9ae6707fc80f31fa96e')
assert digest(scope)=='3cea80b7d1f508e4e9dc5b8156885625a407af8365cbd13110dcc76fab6658f9'
raw=lzma.decompress(scope);assert digest(raw)=='7f951cade0b3eba0fdc712fd33907d97f7bd0c2754f16561c3c1cbc5703b7be4'
R=json.loads(raw);assert len(R)==164 and collections.Counter(r[6]for r in R)=={'cmgrClockGraph.firstEmptyCString':107,'clockTail.firstEmptyCString':57}
assert all(z-a==144 and l=='cmgrHeaderCopy.configurationStamp'for h,i,c,a,z,l,r,n in R)
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==164
p=json.loads(prior);assert p['through']==2628 and p['offsetNamespaces']['extracted']==6379936 and p['offsetNamespaces']['cmgrOutside']==462897
assert not p['counts']and not p['extractedDelta']
checks=[json.loads(lzma.decompress(x))for x in P]
def bands(places):
    out=[];a=0
    while a<144:
        if a not in places:a+=1;continue
        z=a+1
        while z<144 and z in places:z+=1
        out.append([a,z]);a=z
    return out
def getZero(D,guarded,plain,contexts,files):
    C=D['counts'];assert C==dict(contexts=contexts,files=files,guarded=guarded,patternShiftMatches=0,patternShiftTests=4*plain,shiftedEndTests=4*guarded,shiftedEnds=0,zeroExcept100=plain)
    assert len(D['rows'])==guarded and len(D['refused'])==contexts-guarded
    assert sum(r[-1]for r in D['rows'])==plain
    nonzero=collections.Counter()
    for h,i,c,n,hs,a,z,ph,positions,exact in D['rows']:
        assert 0<=a<z<=n and z-a==144 and sorted(set(positions))==positions and all(0<=q<144 for q in positions)
        assert not exact or positions==[100]
        nonzero.update(positions)
    assert {str(k):v for k,v in nonzero.items()}==D['nonzeroPositions']
    zero=set(range(144))-set(nonzero)
    assert bands(zero)==D['invariantZeroRuns']
    return zero
Z0=getZero(checks[0],251,196,278,197);Z1=getZero(checks[1],735,198,874,821);common=bands(Z0&Z1)
assert common==[[3,4],[101,104],[105,108],[109,120],[129,132],[133,136],[137,144]]
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];scopeCounts=collections.Counter();used=set()
for h,i,c,n,hs,a,z,ph,positions,exact in checks[0]['rows']:
    key=h,i,a,z
    if key not in W:continue
    assert W[key][:2]==(c,n)and key not in used
    used.add(key);scopeCounts[W[key][3],exact]+=1
    chosen=[[0,100],[101,144]]if exact else common
    label='cmgrPostStamp.exactPatternZeroBandUnknown'if exact else 'cmgrPostStamp.invariantZeroBandUnknown'
    for x,y in chosen:
        assert all(q not in positions for q in range(x,y))
        counts[label]+=y-x;delta[h,i].append([a+x,a+y,label,2629,'plain'])
        proposal.append([h,i,a+x,a+y,label,'outside',[a,z,hs,ph,exact]])
assert used==set(W)and len(proposal)==348
assert scopeCounts=={('cmgrClockGraph.firstEmptyCString',True):103,('clockTail.firstEmptyCString',True):57,('cmgrClockGraph.firstEmptyCString',False):4}
assert counts=={'cmgrPostStamp.exactPatternZeroBandUnknown':22880,'cmgrPostStamp.invariantZeroBandUnknown':124}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=23004;left['extracted']-=23004
ledger=dict(p,through=2629,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2628/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP1240/original-clock-prefix.json.xz':'67d2f032dab6f1aca1404be10f3c1772df589305cbe9d568dd95ff3704f5dab6','EXP1240/net-clock-prefix.json.xz':'f5e94438822aae5ad2865cdf76da9e58e9f9726fdd61461802450d5fd6fe9c73','CMgr remaining rank through EXP2628':'80819fadba41da4405e6b922a01b5ffa549ea2c9ba67d743fb915d5f360c1833'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
