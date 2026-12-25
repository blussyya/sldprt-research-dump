"""Audit bounded release-dependent CMgr counted strings and History copies."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2650/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2651)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==36222 and nb==326485 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==407867 and digest(enc(remaining))=='b5a93655728d6180ec85df1bb0e4a14ab4e38da1794130323cc37207eca02b0b'
    hits={(h,i,e)for h,i,c,n,hs,a,z,rr in json.loads(lzma.decompress(P[0]))['rows']for s,e,hi,match,fields in rr}
    selected=[q for q in remaining if(q[0],q[1],q[3])in hits and q[5]=='cmgrExternalCopy.pairedTrailerPatternUnknown']
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='a6169733df5f69165c76a9bbe07451ebf1f0cc083330f2c62211665c14635990'
assert tuple(map(digest,P))==('f1355ac51a4f7dfc27d158a7398f2f719f48d263658aa1fb8709e7314bfaaf6a','70d8f91ffe9c54143f79bb0fba92687ebd8d8dc79cb633c16149cf83aebf7ec2')
assert digest(scope)=='629192766220e51712f2bfc47df63a636dcb192ec47155ab10a70fc3deb5882a'
raw=lzma.decompress(scope);assert digest(raw)=='6b87999ede7b2b677a34e7345e81701f403b8b78b27300956c1ec15ce0274ea0'
R=json.loads(raw);assert len(R)==87 and sum(r[4]-r[3]for r in R)==7669
W={(h,i,a):(z,c,n)for h,i,c,a,z,l,r,n in R};assert len(W)==87
p=json.loads(prior);assert p['through']==2650 and p['offsetNamespaces']['extracted']==6298212 and p['offsetNamespaces']['cmgrOutside']==407867
assert sum(p['counts'].values())==16143
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"emptyStrings":251,"historyExact":9,"historyShiftTests":36,"nonemptyRuns":87,"nonemptyStrings":0,"pairs":89,"shiftTests":348,"strings":251}
assert N['counts']=={"emptyStrings":3768,"historyExact":154,"historyShiftTests":616,"nonemptyRuns":2034,"nonemptyStrings":19,"pairs":2774,"shiftTests":8136,"strings":3787}
assert O['bySaveCode']==[[4400,0,1],[7000,0,1],[12000,2,10],[13000,3,8],[15000,3,20],[16000,3,4],[17000,3,15],[18000,3,22],[19000,3,8]]
assert N['bySaveCode']==[[4400,0,27],[4700,0,69],[5000,0,211],[6000,0,97],[7000,0,267],[8000,0,69],[9000,1,687],[10000,2,381],[11000,2,516],[12000,2,44],[13000,3,270],[14000,3,67],[15000,3,44],[16000,3,15],[17000,3,10]]
assert len(O['rows'])==42 and len(N['rows'])==460 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert not any(r[-1]for r in O['shifted']+N['shifted'])
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
for h,i,c,n,hs,a,z,pairs in O['rows']:
    for s,e,end,same,fields in pairs:
        key=h,i,e;assert key in W and key not in used and W[key][1:]==(c,n)
        used.add(key);right=W[key][0]
        assert s<e<e+4==fields[0][0]<end==fields[-1][1]<=right
        assert all(empty and y-x==4 for x,y,empty in fields)
        assert all(v[0]==u[1] for u,v in zip(fields,fields[1:]))
        rows=[(e,e+4,'cmgrExternalCopy.exactHistoryTimeWord')]if same else[]
        rows +=[(x,y,'cmgrExternalCopy.releaseDependentEmptyCString')for x,y,empty in fields]
        for x,y,k in rows:
            assert e<=x<y<=right
            counts[k]+=y-x;delta[h,i].append([x,y,k,2651,'plain']);proposal.append([h,i,x,y,k,'outside',[s,e,end,hs]])
assert len(used)==87 and len(proposal)==260 and counts=={'cmgrExternalCopy.exactHistoryTimeWord':36,'cmgrExternalCopy.releaseDependentEmptyCString':1004}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=1040;left['extracted']-=1040
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=16143
ledger=dict(p,through=2651,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+445,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2650/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP186/atlas.json.xz uncompressed':'a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c','CMgr remaining rank through EXP2650':'b5a93655728d6180ec85df1bb0e4a14ab4e38da1794130323cc37207eca02b0b'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
