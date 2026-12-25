"""Audit the Original-derived and independently confirmed middle Definition journal zero runs."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2630/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'windows.json.xz').read_bytes()
    source=(S/'EXP2112/rank.py').read_text();p0=S/'EXP2112/rank.py'
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='Definition':")
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    ctx={'__name__':'__main__'};argv=sys.argv;sys.argv=['rank',str(S),'scope']
    try:exec(compile(source[:source.index("totals=Counter(")],str(p0),'exec'),ctx)
    finally:sys.argv=argv
    rank=ctx['raw'];assert digest(enc(rank))=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'
    keys={(h,i)for h,i,*_ in rank};spent=collections.defaultdict(list);count=nb=0
    def add(h,i,a,z,k):
        global count,nb
        count+=1;nb+=z-a
        if(h,i)in keys:spent[h,i].append([a,z,k])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2631)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==30349 and nb==273693 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==74491 and digest(enc(remaining))=='680d067c1cf9cd573c22fa4b4c59e266147128f6a04fcdf069c0e3f86483b4ab'
    selected=[q for q in remaining if q[5]=='definitionJournalTail.boundedZeroBridgeUnknown'and q[6]in('definitionJournalTail.terminalZeroBandUnknown','<end>')]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='a3213f0dfdb8ef71a148a9f1c38365de6887402686b6f0c647524538c6cec95e'
assert tuple(map(digest,P))==('0c269c239dd16d66d9010dde695d5e3f977135a614f27910342b81543086011b','411458d7ee0a786de3f1a75cab85fc605c97ae37e93f2b475db7786378006534')
assert digest(scope)=='62208af520b9e3039f91f27d173a2cd6d12f1f88f1faa4d96e98ec7289963060'
raw=lzma.decompress(scope);assert digest(raw)=='b40e18001bb1690141870fd68c38b38a5dd4c431c2366be61b463f79dab971d9'
R=json.loads(raw);assert len(R)==205 and sum(z-a for h,i,c,a,z,l,r,n in R)==21546
assert collections.Counter(r[6]for r in R)=={'definitionJournalTail.terminalZeroBandUnknown':191,'<end>':14}
W={(h,i):(c,a,z,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==205
p=json.loads(prior);assert p['through']==2630 and p['offsetNamespaces']['extracted']==6351004 and p['offsetNamespaces']['definitionOutside']==74491
assert p['counts']=={'clockTail.commonMetadataPrefixFixedBytesUnknown':399,'clockTail.commonMetadataPrefixZeroBandUnknown':5529}
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']==dict(middleBytes=20806,rows=205,tripleShiftMatches=0,tripleShiftTests=820)
assert N['counts']==dict(middleBytes=79772,rows=939,runMatches=4986,runTests=4997,tripleShiftMatches=0,tripleShiftTests=3756)
assert len(O['rows'])==205 and len(N['rows'])==939 and not O['refused']and len(N['refused'])==11
R0={(int(w),l,r)for w,rr in O['derived'].items()for l,r in rr}
assert len(R0)==52 and all(65<=l<r<=w-32 and r-l>=4 for w,l,r in R0)
assert all((w,l,r)in R0 and n<=c and c==N['byWidth'][str(w)]for w,l,r,n,c in N['runPasses'])
G={(w,l,r)for w,l,r,n,c in N['runPasses']if n==c}
failed={(w,l,r)for w,l,r,n,c in N['runPasses']if n<c}
missing=R0-G-failed
assert len(G)==40 and len(failed)==4 and len(missing)==8 and all(w==223 for w,l,r in missing)
assert failed=={(165,65,95),(189,65,95),(199,65,95),(219,166,181)}
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set();k='definitionJournalTail.middleZeroBandUnknown'
for h,i,c,n,hs,a,z,w in O['rows']:
    assert(h,i)in W and(h,i)not in used
    cc,start,stop,length,left,right=W[h,i]
    assert(c,n)==(cc,length)and z-a==w and start==a+65 and stop>=z-32
    used.add((h,i))
    for ww,l,r in sorted(G):
        if ww!=w:continue
        x=a+l;y=a+r;assert start<=x<y<=stop
        counts[k]+=y-x;delta[h,i].append([x,y,k,2631,'plain']);proposal.append([h,i,x,y,k,'outside',[w,l,r,hs]])
assert used==set(W)and len(proposal)==1114 and counts=={k:13583}
left=dict(p['offsetNamespaces']);left['definitionOutside']-=13583;left['extracted']-=13583
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=5928
ledger=dict(p,through=2631,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+399,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2630/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2596/original.json.xz':'3ac394014d4ad47746a875e2aa9c6d13be9980a760c86a9ca1a348fd13622c8a','EXP2596/net.json.xz':'41101ecb7a66632ea0cde266e2284e45058fd1824d0be32038ce5a65f8eb3129','Definition remaining rank through EXP2630':'680d067c1cf9cd573c22fa4b4c59e266147128f6a04fcdf069c0e3f86483b4ab'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
