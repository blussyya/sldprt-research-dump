"""Audit the complete outside words in checked multi-list name-slot rosters."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2623/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2624)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==29436 and nb==243801 and previous==digest(prior)
    selected=[];outside=0
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(spent[h,i]):
            assert cur<=x<y<=z
            if cur<x:
                outside+=x-cur
                if x-cur==4 and k0=='cusProps.guardedNameLeadWordUnknownLE32':
                    selected.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        outside+=z-cur
    assert outside==15438 and enc(selected)==lzma.decompress(scope)
assert digest(prior)=='a3f870ba9b48c1356f680d1968119d1c81a49fe4fa826bff6f1ae63668f37270'
assert list(map(digest,P))==["6aafc859129b4558f64afb9e6d99dc7c06f5ecc3e0d6a36c2f16705cd385acad","ac32bf65c5e8c74d468dfd26d79699a975f856367f9b580d2b37cebdddb7913f"]
assert digest(scope)=='eec73f297a618caecd2f0b201e76129aa7564ea042c373084b73768962653ceb'
raw=lzma.decompress(scope);assert digest(raw)=='89a988c3b1da3965e7eeaa3078805c476d15b23376d1b4ad15d8ea14943caf88'
R=json.loads(raw);assert len(R)==170 and len({r[0]for r in R})==16
assert all(z-a==4 and r=='cusProps.guardedNameLeadWordUnknownLE32'for h,i,c,a,z,l,r,n in R)
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R}
p=json.loads(prior);assert p['through']==2623 and p['offsetNamespaces']['extracted']==6380896 and p['offsetNamespaces']['cusPropsOutside']==15438
delta=collections.defaultdict(list);proposal=[];counts=collections.Counter();role='cusProps.checkedMultiListRosterOrdinalLE32'
for mode,P0,ns,slots,eligible in zip(('original','net'),P,(4,11),(163,205),(8,17)):
    Q=json.loads(lzma.decompress(P0));C=Q['counts']
    assert C['multiCompleteZeroBasedRoster']==ns and C['multiPositiveRows']==slots and C['multiStreams']==eligible
    assert C['multiDistinctWords']==eligible and C['multiAscendingWithinLists']==eligible
    assert len(Q['rows'])==ns and not any(Q['shiftedFullRosters'].values())
    used=set();allWords=0
    for h,i,c,n,hs,g,words in Q['rows']:
        assert len(g)>1 and sum(x[4]for x in g)==len(words)
        assert sorted(v for _,v in words)==list(range(len(words))) and all(x[-1]for x in g)
        assert len({a for a,v in words})==len(words)
        allWords+=len(words)
        if mode!='original':continue
        for a,v in words:
            key=h,i,a,a+4
            if key not in W:continue
            assert key not in used and W[key][:2]==(c,n)
            used.add(key);counts[role]+=4;delta[h,i].append([a,a+4,role,2624,'plain'])
            proposal.append([h,i,a,a+4,role,'outside',[v,len(words),hs]])
    assert allWords==slots
    if mode=='original':assert len(used)==122 and len(delta)==4
assert len(proposal)==122 and counts=={role:488}
left=dict(p['offsetNamespaces']);left['cusPropsOutside']-=488;left['extracted']-=488
assert p['counts']=={'cusProps.advancedPropertyOneLeadUnknownLE16':740,'cusProps.unresolvedShortClassTagBitsLE16':740}
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CusProps']+=1480
ledger=dict(p,through=2624,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+740,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2623/ledger.json':digest(prior),'windows.json.xz':digest(scope)}
pins.update({f'EXP{n}/{m}.json.xz':h for m,ss in {'original':('5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8','5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'),'net':('8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da','f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925')}.items()for n,h in zip((2534,2539),ss)})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
