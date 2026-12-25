"""Audit complete width-matched opaque journal interval copies."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2639/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2640)):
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
    assert sum(q[4]-q[3]for q in remaining)==60908 and digest(enc(remaining))=='35e3668ece4347c6d34544cfdbc8f38ef089fec0937b6f1491d533bd3ebbdda7'
    O0={(h,i):(c,a,z,n)for h,i,c,n,hs,a,z,w,checks in json.loads(lzma.decompress(P[0]))['rows']}
    def guard(l,r):return (l=='definition.journalName'or l.startswith('definitionJournalTail.'))and(r=='<end>'or r.startswith('definitionJournalTail.'))and all('Density'not in t for t in(l,r))
    selected=[q for q in remaining if (q[0],q[1])in O0 and guard(q[5],q[6])and O0[q[0],q[1]][1]<=q[3]<q[4]<=O0[q[0],q[1]][2]]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='e0a844779c9560561fb4eedcc974a2ce4ddacae03e144cc561ab2d71340709ab'
assert tuple(map(digest,P))==('95bce57b1584904fc70974d7905a5c92c386aeeff3b8b308c94c0532b34fcb42','924b7c7774826882eed7b78ba2b53a02517b9f0a8cc1de584be00fceedfb2357')
assert digest(scope)=='112c09c602f73a51a60ae2fc62cd460e157da10d28d7f1670d6a979c04ac4077'
raw=lzma.decompress(scope);assert digest(raw)=='ca4cee34ef8ae936eaad3c9dfd814c2ca15da963f7dc5469289fac52e07c8c51'
R=json.loads(raw);assert len(R)==2572 and sum(r[4]-r[3]for r in R)==13124
p=json.loads(prior);assert p['through']==2639 and p['offsetNamespaces']['extracted']==6325492 and p['offsetNamespaces']['definitionOutside']==60908
assert not p['counts']and not p['extractedDelta']
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"rows":205,"shiftTests":10288,"tripleShiftMatches":0,"tripleShiftTests":820}
assert N['counts']=={"matches":6943,"rows":939,"shiftTests":30124,"tests":7531,"tripleShiftMatches":0,"tripleShiftTests":3756}
assert len(O['rows'])==205 and len(N['rows'])==939 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert len(O['results'])==106 and len(O['derived'])==73 and N['derived']==O['derived']
G={(w,l,r):(d,v)for w,l,r,d,v in O['derived']}
good={(w,l,r)for w,l,r,n,c in N['results']if n==c and c>0}
failed={(w,l,r)for w,l,r,n,c in N['results']if n<c}
missing=set(G)-good-failed
assert len(good)==52 and len(failed)==18 and len(missing)==3 and all(w==223 for w,l,r in missing)
assert len(N['refused'])==588
assert sum(n for w,l,r,n in O['shifted']if(w,l,r)in good)==108
assert sum(n for w,l,r,n in N['shifted']if(w,l,r)in good)==96
W={(h,i):(c,n,hs,a,z,w,{(l,r):d for l,r,d in checks})for h,i,c,n,hs,a,z,w,checks in O['rows']}
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[]
for h,i,c,a,z,l,r,n in R:
    cc,nn,hs,start,stop,w,checks=W[h,i]
    assert(c,n)==(cc,nn)and start<=a<z<=stop
    key=w,a-start,z-start
    if key not in good:continue
    d,isZero=G[key];assert d==checks[a-start,z-start]
    k='definitionJournalTail.widthMatchedOpaqueZeroBytesUnknown'if isZero else 'definitionJournalTail.widthMatchedOpaquePatternUnknown'
    counts[k]+=z-a;delta[h,i].append([a,z,k,2640,'plain']);proposal.append([h,i,a,z,k,'outside',[w,a-start,z-start,hs,d]])
assert len(proposal)==1304 and counts=={'definitionJournalTail.widthMatchedOpaqueZeroBytesUnknown':27,'definitionJournalTail.widthMatchedOpaquePatternUnknown':2834}
left=dict(p['offsetNamespaces']);left['definitionOutside']-=2861;left['extracted']-=2861
ledger=dict(p,through=2640,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2639/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2596/original.json.xz':'3ac394014d4ad47746a875e2aa9c6d13be9980a760c86a9ca1a348fd13622c8a','EXP2596/net.json.xz':'41101ecb7a66632ea0cde266e2284e45058fd1824d0be32038ce5a65f8eb3129','Definition remaining rank through EXP2639':'35e3668ece4347c6d34544cfdbc8f38ef089fec0937b6f1491d533bd3ebbdda7'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
