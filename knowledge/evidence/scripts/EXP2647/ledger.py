"""Audit zero bands between corroborated root History metadata words."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2646/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2647)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==34888 and nb==307495 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==426857 and digest(enc(remaining))=='18c3ecd7edfd1f12d32506393f5e3a975d918205ae0d027d7820f57095f462fc'
    J=collections.defaultdict(list)
    for h,i,c,n,hs,z,k,fields in json.loads(lzma.decompress(P[0]))['rows']:J[h,i].extend((u,v)for u,v,t,d,ranges in fields)
    selected=[q for q in remaining if any(q[3]<v and u<q[4]for u,v in J[q[0],q[1]])]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='417fbaeadd7df2a754b7cd594f32d975816e42aba05459bdc26aba0d8d8c1673'
assert tuple(map(digest,P))==('93c5b2e034594955f2debd0629d50fa371aa122282d2fc547951c617de7764d7','c84167c81285edec4d4d3ce2bce64a7944036a22c3d176e5d869c39ad318d6d5')
assert digest(scope)=='5dcb740f6270c9819d2aac30a2458d3220eea9c941ded0e1b69f1111070cee04'
raw=lzma.decompress(scope);assert digest(raw)=='a394d0037ebb327864b3d717099b81eeb925bce22ed2bbf12bb1f482c30c8b16'
R=json.loads(raw);assert len(R)==356 and sum(r[4]-r[3]for r in R)==1780
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==356
p=json.loads(prior);assert p['through']==2646 and p['offsetNamespaces']['extracted']==6317202 and p['offsetNamespaces']['cmgrOutside']==426857
assert sum(p['counts'].values())==3019
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"clockRows":152,"noClockRows":26,"pairedShiftTests":712,"shiftTests":1424}
assert N['counts']=={"clockRows":445,"noClockRows":49,"pairedShiftTests":1976,"shiftTests":3952}
assert len(O['rows'])==178 and len(N['rows'])==494 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert sum(r[-1]for r in O['shifted'])==178 and sum(r[-1]for r in N['shifted'])==494
assert not any(r[-1]for r in O['shifted']+N['shifted']if r[1]=='paired')
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
for h,i,c,n,hs,z,k,fields in O['rows']:
    assert [(a,b,t)for a,b,t,d,ranges in fields]==[(z-64,z-56,'between'),(z-52,z-50,'afterDay')]
    for a,b,t,d,ranges in fields:
        assert ranges==[[0,b-a]] and d==digest(bytes(b-a))
        key=h,i,a,b;assert key in W and key not in used and W[key][:2]==(c,n)
        used.add(key)
        label='cmgrStart.historyPairZeroBandUnknown'if k=='clock'else 'cmgrRootWithoutClock.historyPairZeroBandUnknown'
        counts[label]+=b-a;delta[h,i].append([a,b,label,2647,'plain']);proposal.append([h,i,a,b,label,'outside',[k,z,t,hs]])
assert used==set(W)and len(proposal)==356
assert counts=={'cmgrStart.historyPairZeroBandUnknown':1520,'cmgrRootWithoutClock.historyPairZeroBandUnknown':260}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=1780;left['extracted']-=1780
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=3019
ledger=dict(p,through=2647,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+675,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2646/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2521/original.json.xz':'4eea7d1801dc5060979e0f0929916f1ffed23c805c3bb6f098a4df2dfa397c37','EXP2521/net.json.xz':'e133ed80c3c5823de0e6b81ca063e33dbb6089364d26b9d3cd940d8d2ad2d6da','EXP2558/original.json.xz':'faf567bec47de77bd92bf3ba891eeb10c020cf9eecdea22720599f7559ecaa1a','EXP2558/net.json.xz':'97363e864aba86da2b5dc2f110da68146668da976fe5ac9821af864b7faf10ae','CMgr remaining rank through EXP2646':'18c3ecd7edfd1f12d32506393f5e3a975d918205ae0d027d7820f57095f462fc'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
