"""Audit the 370 complete outside short property-lead gaps."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2622/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2623)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==28696 and nb==242321 and previous==digest(prior)
    selected=[];outside=0
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(spent[h,i]):
            assert cur<=x<y<=z
            if cur<x:
                outside+=x-cur
                if x-cur==4 and(left,k0)==('cusProps.advancedPropertyLocalClassTagLE16','cusProps.boundedOpaqueUnicodeCString'):
                    selected.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        outside+=z-cur
    assert outside==16918 and enc(selected)==lzma.decompress(scope)
assert digest(prior)=='f88a665886156504573a8131f3945995e9a3fe9b57add119ebb1668a097761ec'
assert list(map(digest,P))==["e4cdad63701ad6e3fd0fab17e87d201b70eed3f2825e7de361d8c607d232d146","a4932cb0de12a7aa034efce06fc2e41806d2ac1d26f6cd72c46d578602d68239"]
assert digest(scope)=='5c13bb1f31156f55ff0f6c125ba69a6d1b736397ab3f5a90af58a63d3d2625ba'
raw=lzma.decompress(scope);assert digest(raw)=='242321b93206f6f69fadc5b501738efe5ee546f23b3d0f43576090ff584acf63'
R=json.loads(raw);assert len(R)==370 and len({r[0]for r in R})==15
assert all(z-a==4 and(l,r)==('cusProps.advancedPropertyLocalClassTagLE16','cusProps.boundedOpaqueUnicodeCString')for h,i,c,a,z,l,r,n in R)
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R}
p=json.loads(prior);assert p['through']==2622 and p['offsetNamespaces']['extracted']==6382376 and p['offsetNamespaces']['cusPropsOutside']==16918
delta=collections.defaultdict(list);proposal=[];counts=collections.Counter()
for mode,P0,ns,nalias,direct,delay in zip(('original','net'),P,(502,1083),(126,39),(87,30),(39,9)):
    Q=json.loads(lzma.decompress(P0));C=Q['counts']
    assert C==dict(delayed=delay,direct=direct,earlierAllocation=nalias,exactEarlierAlias=nalias,oneLead=ns,shapeShiftTests=ns*4,shiftTests=nalias*4,shortTagBits=ns,standardBridges=ns)
    assert not any(Q['shapeShifted'].values())and not any(Q['shifted'].values())
    assert len(Q['shapeRows'])==ns and len(Q['rows'])==nalias and len(Q['refused'])==ns-nalias
    alias={(h,i,a,z)for h,i,c,n,hs,lo,hi,q,a,z,at,slot,reason,exp in Q['rows']}
    unresolved={(h,i,q+14,q+18)for h,i,c,lo,hi,q,reason in Q['refused']}
    assert len(alias)==nalias and len(unresolved)==ns-nalias and not(alias&unresolved)
    keys={(h,i,a,z)for h,i,c,n,hs,lo,hi,a,z,exp in Q['shapeRows']}
    assert len(keys)==ns and keys==alias|unresolved
    if mode!='original':continue
    used=set()
    for h,i,c,n,hs,lo,hi,a,z,exp in Q['shapeRows']:
        key=h,i,a,z
        if key not in W:continue
        assert key in unresolved and W[key][:2]==(c,n)and lo<=a<a+2<z<=hi and z-a==4
        used.add(key)
        for x,y,k in ((a,a+2,'cusProps.advancedPropertyOneLeadUnknownLE16'),(a+2,z,'cusProps.unresolvedShortClassTagBitsLE16')):
            counts[k]+=y-x;delta[h,i].append([x,y,k,2623,'plain']);proposal.append([h,i,x,y,k,'outside',[lo,hi,a,z,hs,exp]])
    assert used==set(W)and len(unresolved-used)==6
assert len(proposal)==740 and counts=={'cusProps.advancedPropertyOneLeadUnknownLE16':740,'cusProps.unresolvedShortClassTagBitsLE16':740}
left=dict(p['offsetNamespaces']);left['cusPropsOutside']-=1480;left['extracted']-=1480
assert not p['counts']and not p['extractedDelta']
ledger=dict(p,through=2623,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2622/ledger.json':digest(prior),'windows.json.xz':digest(scope)}
pins.update({f'EXP{n}/{m}.json.xz':h for m,ss in {"original":["12f90548791140dbcb862e0ec3feee78b0916581360cc85647ca94e6f7843777","2fcc87927629acef7156d78ea9541704737aacb9d4710fd27a566062634ec51d","8b59361744b27abc131a07c39d856f99b73a9e8ceef399834dc2bd4f7c75822c","66b770a88740c91d3249ef3abf9297ed3a7b9de745b32e81e485c30e5ac8b774"],"net":["dc9e6acedd8ec64635deb2eb093597dd2d373250527e83128c380fb7c81560b0","24a1c4e548e42d3682971bbaa7edf44949605640d97ff2baa0afb89791f7abb9","72ef54e7a22018fdf71929c616fde0e4d06ef7dfa16d963c2e66da8b8b15d332","aaf90fc3c05ea3797b0bc23188ca3669406c9d41f8ad018d6aad9eb0b3e4aed5"]}.items()for n,h in zip((2536,2538,2540,2542),ss)})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
