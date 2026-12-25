"""Audit the alternate property-child framing and invariant suffix zero bytes."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2632/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2633)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==31463 and nb==287276 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==14612 and digest(enc(remaining))=='b740b36d64fb1fd20ef0ee528fe0221a05d9e68b357c8925a65f81d832548eea'
    wanted={(r[0],r[1],r[7])for r in json.loads(lzma.decompress(P[0]))['rows']}
    selected=[q for q in remaining if(q[0],q[1],q[3])in wanted]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='c396281483dc3027d45869475ec219624afdadc90141f9916a3eea28d8ecc74e'
assert tuple(map(digest,P))==('b5070c2fcf8ca16084966ebee12794bf6f828beab7a75112b516552061d2e02d','066e8d751de6666c1a5d969b8a487e7507d69cde6b4da37efba8dcd45b590b1c')
assert digest(scope)=='b530e336d7e4ebf1795b90e9621bff9f8c0e7f1b940820a0502f15b21472fd28'
raw=lzma.decompress(scope);assert digest(raw)=='caff2dd491ee97397d8dfe77e6e87248cee8c6345ae442cc59c31f32a0e533f7'
R=json.loads(raw);assert len(R)==68 and sum(z-a for h,i,c,a,z,l,r,n in R)==7330
assert collections.Counter(r[6]for r in R)=={'cusProps.checkedPropertyOrdinalLE32':49,'cusProps.guardedNameLeadWordUnknownLE32':19}
assert all(l=='cusProps.advancedPropertyLocalClassTagLE16'for h,i,c,a,z,l,r,n in R)
W={(h,i,a):(c,z,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==68
p=json.loads(prior);assert p['through']==2632 and p['offsetNamespaces']['extracted']==6337421 and p['offsetNamespaces']['cusPropsOutside']==14612
assert not p['counts']and not p['extractedDelta']
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[];used=set()
for mode,b,ns,frameBytes in zip(('original','net'),P,(68,212),(6166,17476)):
    D=json.loads(lzma.decompress(b));C=D['counts'];assert C==dict(checkedLaterFrames=ns,frameBytes=frameBytes,intervals=ns,leadShiftTests=ns*4,shortLeadBytes=ns*4,stringShiftTests=ns*8)
    assert len(D['rows'])==ns and not D['refused']and not any(D['shifted'].values())
    nz=collections.Counter()
    for h,i,c,n,hs,a,z,t,end,fs,k,positions in D['rows']:
        assert end==t+4 and fs[0][0]==end and fs[0][1]==fs[1][0]and fs[1][1]+12==z
        assert sorted(set(positions))==positions and all(0<=q<12 for q in positions)and not set(positions)&{1,2,3}
        nz.update(positions)
        if mode!='original':continue
        key=h,i,t;assert key in W and key not in used
        cc,stop,nn,l,r=W[key];assert(cc,nn)==(c,n)and stop==z+(4 if r=='cusProps.guardedNameLeadWordUnknownLE32'else 0)
        used.add(key)
        spans=[(t,t+2,'cusProps.advancedPropertyOneLeadUnknownLE16'),(t+2,end,'cusProps.unresolvedShortClassTagBitsLE16')]
        spans.extend((x,y,'cusProps.alternateChildOpaqueUnicodeCString')for x,y in fs)
        spans.append((z-11,z-8,'cusProps.alternateSuffixInvariantZeroBandUnknown'))
        for x,y,label in spans:
            assert t<=x<y<=stop
            counts[label]+=y-x;delta[h,i].append([x,y,label,2633,'plain']);proposal.append([h,i,x,y,label,'outside',[a,z,t,hs]])
    assert {str(k):v for k,v in nz.items()}==D['suffixNonzero']and set(nz)=={0,4,5,6,7,8,9,10,11}
assert used==set(W)and len(proposal)==340
assert counts=={'cusProps.advancedPropertyOneLeadUnknownLE16':136,'cusProps.unresolvedShortClassTagBitsLE16':136,'cusProps.alternateChildOpaqueUnicodeCString':6166,'cusProps.alternateSuffixInvariantZeroBandUnknown':204}
left=dict(p['offsetNamespaces']);left['cusPropsOutside']-=6642;left['extracted']-=6642
ledger=dict(p,through=2633,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2632/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2544/original.json.xz':'57ee20d46b0dcd0f4dedaddacf57a71bb744b6776cf6602dcc2f16c992b9ca04','EXP2544/net.json.xz':'8b441ef996596018b24571cb02dc43606e43d0ffc1dbba8dfde9c2a5fd06a767','CusProps remaining rank through EXP2632':'b740b36d64fb1fd20ef0ee528fe0221a05d9e68b357c8925a65f81d832548eea'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
