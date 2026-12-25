"""Audit bounded document-path pairs of simple Header2 counted strings."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2637/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2638)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==32702 and nb==296881 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==432200 and digest(enc(remaining))=='0029c3b524d50f8d8d3c85d60ca517f11c2a3156f74d1c92744a60b3b228b5b1'
    J=collections.defaultdict(list)
    for h,i,c,n,hs,j,x,y,hits,pairs in json.loads(lzma.decompress(P[0]))['rows']:J[h,i].extend((a-2,z)for a,b,w,z in pairs)
    selected=[q for q in remaining if any(q[3]<v and u<q[4]for u,v in J[q[0],q[1]])]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='fa63bd0627176e5960a79793339396878e2775aced2409b9c2f826866ed3a2e1'
assert tuple(map(digest,P))==('c5f230ae3539999af43c3243b322d332f681475ce947b7bb199479d3c25a4ecb','6424eab23d8fed2aa91c866712e8d202885b17b086c0cf0e3ce291b5e868e01e')
assert digest(scope)=='629a95f426542a8964437650c1fd8b61c6aa3c72eaf95d68d82c7175dca60c55'
raw=lzma.decompress(scope);assert digest(raw)=='e4cd8470d51f32fdbb3bb458797133a7a217275fa81fe72945f12b1a62a76be6'
R=json.loads(raw);assert len(R)==28
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n in R:W[h,i].append((a,z,c,n,l,r))
p=json.loads(prior);assert p['through']==2637 and p['offsetNamespaces']['extracted']==6327816 and p['offsetNamespaces']['cmgrOutside']==432200
assert sum(p['counts'].values())==88
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"exactStringHits":173,"filesWithExactString":166,"multiplePairFiles":0,"pairShiftTests":76,"pathPairs":19,"sameHighTagBits":19,"sourceStrings":166,"uniquePairFiles":19}
assert N['counts']=={"exactStringHits":816,"filesWithExactString":756,"multiplePairFiles":0,"pairShiftTests":1276,"pathPairs":319,"sameHighTagBits":319,"sourceStrings":757,"uniquePairFiles":319}
assert not any(O['shifted'].values())and not any(N['shifted'].values())
assert len(O['rows'])==166 and len(N['rows'])==757
assert not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];by=collections.Counter();used=set()
for h,i,c,n,hs,j,x,y,hits,pairs in O['rows']:
    if not pairs:continue
    assert len(pairs)==1
    a,b,q,z=pairs[0];assert b+2==q and [q,z]in hits and z-q==y-x
    k0='cmgrExternalCopy.simpleHeaderPairRepeatedHighTagBitsUnknown'
    for u,v,k in ((a-2,a,k0),(a,b,'cmgrExternalCopy.simpleHeaderPairedPathCString'),(b,q,k0),(q,z,'cmgrExternalCopy.simpleHeaderPairedBasenameCString')):
covers=[r for r in W[h,i]if r[0]<v and u<r[1]]
        if not covers:continue
        assert len(covers)==1
        s,t,cc,nn,l,r=covers[0];assert s<=u<v<=t and(cc,nn)==(c,n)
        used.add((h,i,s,t));counts[k]+=v-u;by[c]+=1
        delta[h,i].append([u,v,k,2638,'plain']);proposal.append([h,i,u,v,k,'outside',[j,x,y,hs]])
assert len(used)==28 and len(proposal)==58
assert counts=={'cmgrExternalCopy.simpleHeaderPairedPathCString':1758,'cmgrExternalCopy.simpleHeaderPairedBasenameCString':490,'cmgrExternalCopy.simpleHeaderPairRepeatedHighTagBitsUnknown':76}
left=dict(p['offsetNamespaces']);added=sum(counts.values());left['cmgrOutside']-=added;left['extracted']-=added
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=88
ledger=dict(p,through=2638,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+13,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2637/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2564/original.json.xz':'df3b346dbf29b9fe27efa4f1b729e6b4c7eced4de2b6f50492bb58bffc37d9c2','EXP2564/net.json.xz':'a4a571b533991a164d4d780cd38803468b13f79c7dd30472ce51fe4c1095486d','CMgr remaining rank through EXP2637':'0029c3b524d50f8d8d3c85d60ca517f11c2a3156f74d1c92744a60b3b228b5b1'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
