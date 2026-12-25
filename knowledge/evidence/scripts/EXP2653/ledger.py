"""Audit bounded fixed CMgr clock-tail metadata bytes."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2652/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2653)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==36680 and nb==328544 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==405808 and digest(enc(remaining))=='128ce27db6ed8b970a8e9a971842cf6d5497089278a205113bbbeb285ac92f8c'
    hits={(h,i,a+104,z)for h,i,c,n,hs,a,z,terminal,fields in json.loads(lzma.decompress(P[0]))['rows']}
    selected=[q for q in remaining if(q[0],q[1],q[3],q[4])in hits and q[5]=='clockTail.commonMetadataPrefixZeroBandUnknown'and q[6]=='configuration.namedNode']
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='a14004ac6447be263ddc2407b34510160133181ed1b1e8d05c5d59798e341904'
assert tuple(map(digest,P))==('d4d11799518c2ff96d0cb5bcb33bc36734510d53ab5d83c1cac1f0a67189fb47','e299e1e2f63a203fe9898b0d89454da322804b585df64074d6b46d7f562d09e9')
assert digest(scope)=='acb0160f24e54dd73d422f4f5f5b4b56844d0b75c87c04759055a02199bde85a'
raw=lzma.decompress(scope);assert digest(raw)=='74638bbbd2c534a4c84a9a806b78442f3781907a3ab7ab77afddde4c351411ac'
R=json.loads(raw);assert len(R)==57 and sum(r[4]-r[3]for r in R)==14514
W={(h,i,a,z):(c,n)for h,i,c,a,z,l,r,n in R};assert len(W)==57
p=json.loads(prior);assert p['through']==2652 and p['offsetNamespaces']['extracted']==6296153 and p['offsetNamespaces']['cmgrOutside']==405808
assert sum(p['counts'].values())==1019
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"frontBytes":395,"frontMatches":57,"frontShiftTests":228,"suffixMatches":55,"suffixRefusals":1,"suffixShiftTests":220,"windows":57}
assert N['counts']=={"frontBytes":51,"frontMatches":9,"frontShiftTests":36,"suffixMatches":3,"suffixRefusals":3,"suffixShiftTests":12,"windows":9}
assert O['bySaveCode']==[[7000,112,False,1],[9000,363,True,55],[9000,365,False,1]]
assert N['bySaveCode']==[[7000,112,False,2],[7000,5727,False,1],[9000,114,False,3],[9000,403,True,1],[9000,751,True,1],[9000,1270,True,1]]
assert len(O['rows'])==57 and len(N['rows'])==9 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert not any(r[-1]for r in O['shifted']+N['shifted']if r[1]!='frontMask')
assert sum(r[-1]for r in O['shifted']+N['shifted']if r[1]=='frontMask')==1
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
for h,i,c,n,hs,a,z,terminal,fields in O['rows']:
    key=h,i,a+104,z;assert key in W and key not in used and W[key]==(c,n)
    used.add(key);last=a+104
    for x,y,k in fields:
        assert last<=x<y<=z
        last=y;k='clockTail.'+k
        counts[k]+=y-x;delta[h,i].append([x,y,k,2653,'plain']);proposal.append([h,i,x,y,k,'outside',[a,z,terminal,hs]])
assert len(used)==57 and len(proposal)==225 and counts=={'clockTail.fixedFrontPatternUnknown':395,'clockTail.fixedTerminalCopyUnknown':1870}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=2265;left['extracted']-=2265
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=1019
ledger=dict(p,through=2653,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+198,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2652/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP186/atlas.json.xz uncompressed':'a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c','CMgr remaining rank through EXP2652':'128ce27db6ed8b970a8e9a971842cf6d5497089278a205113bbbeb285ac92f8c'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
