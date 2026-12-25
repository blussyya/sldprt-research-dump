"""Audit bounded CMgr document path/name pairs and fixed local framing."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2649/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2650)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==35777 and nb==310342 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==424010 and digest(enc(remaining))=='3d618e737546760980a4f4b5799c9649b0122d81892ed913ff9608a8f923fe28'
    def metadata(k):return k=='managerObjects.configurationString'or k.startswith(('cmgrExternalCopy.','cmgrExternalDocument.','cmgrLiteralDocument.'))
    selected=[q for q in remaining if metadata(q[5])and(metadata(q[6])or q[6]in('managerCreationList.creationListClass','<end>'))]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='c157b3e2358de1d0f49f52cb07ca9fa5924daeb779be8d3fd83137ecf3c2a49d'
assert tuple(map(digest,P))==('af40495c83141423191a635d88dc3d9d677bcc43580f4c48ee15f201ebba0ec7','92477eeb97a60f93eeb71abc368927aeea470fe2e795284711187cf3d2d9774f')
assert digest(scope)=='6a3eccfd0edde1ac9101dc8b6caf529073766b66c910a9cb85791c86c596a928'
raw=lzma.decompress(scope);assert digest(raw)=='553f9abd9263db3d754d3bb6175940d166b0da084504e95b2f554f349a1d5433'
R=json.loads(raw);assert len(R)==188 and sum(r[4]-r[3]for r in R)==41586
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==188
p=json.loads(prior);assert p['through']==2649 and p['offsetNamespaces']['extracted']==6314355 and p['offsetNamespaces']['cmgrOutside']==424010
assert sum(p['counts'].values())==889
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"nameExactStem":3,"paired":89,"pairedBytes":16143,"pathHasDirectory":89,"positiveWindows":44,"shiftTests":356,"streams":118,"trailer020000":89,"windows":188,"windowsWithEarlierLiteralPool":188}
assert N['counts']=={"nameExactStem":276,"paired":2774,"pairedBytes":399010,"pathHasDirectory":2774,"positiveWindows":673,"shiftTests":11096,"streams":1000,"trailer020000":2774,"windows":1000,"windowsWithEarlierLiteralPool":999}
assert O['bySaveCode']=={"4400":1,"7000":1,"12000":10,"13000":8,"15000":20,"16000":4,"17000":15,"18000":22,"19000":8}
assert N['bySaveCode']=={"4400":27,"4700":69,"5000":211,"6000":97,"7000":267,"8000":69,"9000":687,"10000":381,"11000":516,"12000":44,"13000":270,"14000":67,"15000":44,"16000":15,"17000":10}
assert len(O['rows'])==44 and len(N['rows'])==673 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert len({r[0]for r in O['rows']})==40
assert not any(O['shifted'].values())and not any(N['shifted'].values())and not O['refused']and not N['refused']
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
labels={'tag':'cmgrExternalCopy.pairedHighTagBitsUnknown','path':'cmgrExternalCopy.boundedPartPathCString','name':'cmgrExternalCopy.boundedPairedBasenameCString','trailer':'cmgrExternalCopy.pairedTrailerPatternUnknown'}
for h,i,c,n,hs,a,z,ext,handle,pairs in O['rows']:
    key=h,i,a,z;assert key in W and key not in used and W[key][:2]==(c,n)
    used.add(key);last=a
    for s,x,y,lo,hi,e,tag in pairs:
        assert max(last,ext,handle)<=s<x<y<lo<hi<e<=z and x==s+2 and lo==y+2 and e==hi+3 and tag=='020000'
        last=e
        for u,v,k in ((s,x,'tag'),(x,y,'path'),(y,lo,'tag'),(lo,hi,'name'),(hi,e,'trailer')):
            k=labels[k];counts[k]+=v-u;delta[h,i].append([u,v,k,2650,'plain']);proposal.append([h,i,u,v,k,'outside',[s,x,y,lo,hi,hs]])
assert len(used)==44 and len(proposal)==445
assert counts=={'cmgrExternalCopy.pairedHighTagBitsUnknown':356,'cmgrExternalCopy.boundedPartPathCString':12978,'cmgrExternalCopy.boundedPairedBasenameCString':2542,'cmgrExternalCopy.pairedTrailerPatternUnknown':267}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=16143;left['extracted']-=16143
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=889
ledger=dict(p,through=2650,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+355,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2649/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP186/atlas.json.xz uncompressed':'a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c','CMgr remaining rank through EXP2649':'3d618e737546760980a4f4b5799c9649b0122d81892ed913ff9608a8f923fe28'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
