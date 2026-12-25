"""Audit the bounded metadata CString frames before a checked literal class."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2624/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'windows.json.xz').read_bytes()
    source=(S/'EXP2112/rank.py').read_text();p0=S/'EXP2112/rank.py'
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='CusProps':")
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    ctx={'__name__':'__main__'};argv=sys.argv;sys.argv=['rank',str(S),'scope']
    try:exec(compile(source[:source.index("totals=Counter(")],str(p0),'exec'),ctx)
    finally:sys.argv=argv
    rank=ctx['raw'];assert digest(enc(rank))=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
    keys={(h,i)for h,i,*_ in rank};spent=collections.defaultdict(list);count=nb=0
    def add(h,i,a,z,k):
        global count,nb
        count+=1;nb+=z-a
        if(h,i)in keys:spent[h,i].append([a,z,k])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2625)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==29558 and nb==244289 and previous==digest(prior)
    selected=[];outside=0
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(spent[h,i]):
            assert cur<=x<y<=z
            if cur<x:
                outside+=x-cur
                if (left,k0)==('cusProps.guardedNameTrailingZeroWordUnknown','cusProps.literalClassDeclaration'):
                    selected.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        outside+=z-cur
    assert outside==14950 and enc(selected)==lzma.decompress(scope)
assert digest(prior)=='f46f416aa5852548c3b2aae876a0868975caf2afd5bddf417c39564397152b14'
assert list(map(digest,P))==["62e3528d1aad487ac67650b57e499e090a3c3662e9591ba8cd83f315a71c3e06","e33d39cc8fbc512364beaa0aef5fe997012908af9c61c37589c7f6fb71feb120"]
assert digest(scope)=='85df58badc3c1ae24ee1515da898eefb084790054b76a7135697953702607974'
raw=lzma.decompress(scope);assert digest(raw)=='a89a1a00b8653a6f48606f617669f9e80c6274598432ac78642449bfe11bfd5b'
R=json.loads(raw);assert len(R)==42 and sum(z-a for h,i,c,a,z,l,r,n in R)==1344
assert all((l,r)==('cusProps.guardedNameTrailingZeroWordUnknown','cusProps.literalClassDeclaration')for h,i,c,a,z,l,r,n in R)
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R}
p=json.loads(prior);assert p['through']==2624 and p['offsetNamespaces']['extracted']==6380408 and p['offsetNamespaces']['cusPropsOutside']==14950
delta=collections.defaultdict(list);proposal=[];counts=collections.Counter();k='cusProps.boundedPreLiteralOpaqueUnicodeCString'
widths={'moCutListPropContainer_c':(12,14),'moCusPropPRP_c':(16,),'moCusPropStringElem_c':(16,)}
originalClasses=collections.Counter()
for mode,P0,ns,eligible,excluded,miss,bs in zip(('original','net'),P,(55,98),(55,106),(24,73),(0,8),(2404,4524)):
    Q=json.loads(lzma.decompress(P0));C=Q['counts']
    assert C['checkedStringPairs']==ns and C['eligibleLiteralFence']==eligible and C['excludedPhysicalClassFence']==excluded
    assert C['stringBytes']==bs and C['shiftTests']==ns*8 and not any(Q['shifted'].values())
    assert len(Q['rows'])==ns and len(Q['refused'])==miss
    used=set()
    for h,i,c,n,hs,a,z,kind,fs,suffix in Q['rows']:
        assert len(fs)==2 and fs[0][0]==a and fs[0][1]==fs[1][0] and fs[1][1]+suffix==z
        assert suffix in widths[kind]
        key=h,i,a,z
        if mode!='original'or key not in W:continue
        assert key not in used and W[key][:2]==(c,n)
        used.add(key);originalClasses[kind]+=1
        for x,y in fs:
            assert a<=x<y<=z and (y-x)>=4 and (y-x)%2==0
            counts[k]+=y-x;delta[h,i].append([x,y,k,2625,'plain']);proposal.append([h,i,x,y,k,'outside',[a,z,kind,suffix,hs]])
    if mode=='original':assert len(used)==18 and originalClasses=={'moCutListPropContainer_c':14,'moCusPropPRP_c':3,'moCusPropStringElem_c':1}
assert len(proposal)==36 and counts=={k:338}
left=dict(p['offsetNamespaces']);left['cusPropsOutside']-=338;left['extracted']-=338
assert p['counts']=={'cusProps.checkedMultiListRosterOrdinalLE32':488}
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CusProps']+=488
ledger=dict(p,through=2625,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+122,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2624/ledger.json':digest(prior),'windows.json.xz':digest(scope)}
pins.update({f'EXP{n}/{m}.json.xz':h for m,ss in {'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','fa3128cc5879b5544e697136e6944de59b85dbd072fa72c18d2b39af200ba09d'),'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','baf560949f482325782866c9acc486ab256a0f1b2199c7263c973c87bad6c4a3')}.items()for n,h in zip((2534,2598),ss)})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
