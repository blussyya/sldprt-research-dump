"""Audit exact document-path pairs and bounded high-bit tag gaps."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2636/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2637)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==32689 and nb==296793 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==432288 and digest(enc(remaining))=='438e1bc270b8464adbbe06efb9acdae2fe4c81734cb5fc3b23449a9d5132a167'
    J=collections.defaultdict(list)
    for h,i,c,x,y,lo,hi,pairs in json.loads(lzma.decompress(P[0]))['pairs']:J[h,i].extend((a,z)for a,b,w,z in pairs)
    selected=[q for q in remaining if any(q[3]<v and u<q[4]for u,v in J[q[0],q[1]])]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='fe4d01fb034dd41d11c397e08540b9d6c34fc10fdf0c4c708f31f776a2d95093'
assert tuple(map(digest,P))==('97ab3b960985aa193600ab309ee226d4eb0e9d028bb4567fac0972617126299e','e5ac08827224e70598eacd0b9b508cf71066ac7a5f17f2c251b782c25eadcebd')
assert digest(scope)=='3a24ed925e969a9260f02efc0df2f5dfe7b126822627c12b71f46afe1c00b570'
raw=lzma.decompress(scope);assert digest(raw)=='e3110b2644e57797b1a5f1eb5b91cfcc8acf086abdedb19bdf6456b8e98d4760'
R=json.loads(raw);assert len(R)==11
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n in R:W[h,i].append((a,z,c,n,l,r))
p=json.loads(prior);assert p['through']==2636 and p['offsetNamespaces']['extracted']==6327904 and p['offsetNamespaces']['cmgrOutside']==432288
assert sum(p['counts'].values())==1677
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"basenameFiles":22,"basenameHits":22,"basenameShiftTests":88,"pairShiftTests":88,"pairedFiles":22,"pairedHighTag":22,"pairedPaths":22,"pathFiles":22,"pathHits":22,"pathShiftTests":88,"sourcePaths":22}
assert N['counts']=={"basenameFiles":182,"basenameHits":188,"basenameShiftTests":752,"pairShiftTests":728,"pairedFiles":182,"pairedHighTag":182,"pairedPaths":182,"pathFiles":182,"pathHits":182,"pathShiftTests":728,"sourcePaths":182}
assert not any(r[-1]for r in O['shifted']+N['shifted'])
assert len(O['pairs'])==22 and len(N['pairs'])==182
assert not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
S0={(h,i,k):(c,n,hs,j,a,z,w,hits)for h,i,c,n,hs,j,a,z,k,w,hits in O['rows']}
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];by=collections.Counter();used=set()
for h,i,c,x,y,lo,hi,pairs in O['pairs']:
    assert len(pairs)==1
    a,b,q,z=pairs[0];assert b+2==q
    cc,n,hs,j,xx,yy,w,hits=S0[h,i,'path'];assert (cc,xx,yy,w,hits)==(c,x,y,b-a,[[a,b]])
    cc,nn,hsh,jj,ll,hh,ww,hhits=S0[h,i,'basename'];assert(cc,nn,hsh,jj,ll,hh,ww,hhits)==(c,n,hs,j,lo,hi,z-q,[[q,z]])
    for u,v,k in ((a,b,'cmgrExternalCopy.headerPairedPathCString'),(b,q,'cmgrExternalCopy.headerPairHighTagBitsUnknown'),(q,z,'cmgrExternalCopy.headerPairedBasenameCString')):
        covers=[r for r in W[h,i]if r[0]<v and u<r[1]]
        if not covers:continue
        assert len(covers)==1
        s,t,cc,nn,l,r=covers[0];assert s<=u<v<=t and(cc,nn)==(c,n)
        used.add((h,i,s,t));counts[k]+=v-u;by[c]+=1
        delta[h,i].append([u,v,k,2637,'plain']);proposal.append([h,i,u,v,k,'outside',[j,x,y,lo,hi,hs]])
assert len(used)==11 and len(proposal)==13
assert counts=={'cmgrExternalCopy.headerPairedPathCString':46,'cmgrExternalCopy.headerPairedBasenameCString':20,'cmgrExternalCopy.headerPairHighTagBitsUnknown':22}
left=dict(p['offsetNamespaces']);added=sum(counts.values());left['cmgrOutside']-=added;left['extracted']-=added
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=1677
ledger=dict(p,through=2637,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+684,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2636/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2567/original.json.xz':'032d8c5d3c6f9d3784d2ebe2ef2c882a136d3973a4d645458536b7be836b9a2d','EXP2567/net.json.xz':'bc8820d0e5a3f76a1525595ab1b01b711aee6f0ae6bae843e806b96af4e0ff0a','CMgr remaining rank through EXP2636':'438e1bc270b8464adbbe06efb9acdae2fe4c81734cb5fc3b23449a9d5132a167'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
