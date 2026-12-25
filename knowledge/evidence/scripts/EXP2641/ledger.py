"""Audit bounded external-document bridge framing in Header2."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2640/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'windows.json.xz').read_bytes()
    source=(S/'EXP2112/rank.py').read_text();p0=S/'EXP2112/rank.py'
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='Header2':")
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    ctx={'__name__':'__main__'};argv=sys.argv;sys.argv=['rank',str(S),'scope']
    try:exec(compile(source[:source.index("totals=Counter(")],str(p0),'exec'),ctx)
    finally:sys.argv=argv
    rank=ctx['raw'];assert digest(enc(rank))=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'
    keys={(h,i)for h,i,*_ in rank};spent=collections.defaultdict(list);count=nb=0
    def add(h,i,a,z,k):
        global count,nb
        count+=1;nb+=z-a
        if(h,i)in keys:spent[h,i].append([a,z,k])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2641)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==34064 and nb==302066 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==38985 and digest(enc(remaining))=='368df47ac3ae7dcc3e79cd2fd4298e93ab6f00770a9b0ced95f0ce9c094ce082'
    selected=[q for q in remaining if(q[5],q[6])==('headerLog.externalShapeFinalCStringUnknownRole','headerLongString.moExtObjectClassTagLocalMatchLE16')]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='fea20e58b46b6cdbc2d5a400e5f167c8b82c81c4b84ace68f513c3f11fb70542'
assert tuple(map(digest,P))==('a5a22525f018585f54da52f917eb64df280fe291d8536ea8851d6df0cbda53c2','70de3bc34325af5cd58b95ac9a3e1cfbe5bfe9986a3a8348e3ab6f6f6ee227bb')
assert digest(scope)=='68cf971b9e2a49b9c1af8b427e01af172546a2181634058e8507a4140cb8505f'
raw=lzma.decompress(scope);assert digest(raw)=='0ed81069e5e648b9753a4489365f83a02c9443f9109769c543c61133fd52f9ed'
R=json.loads(raw);assert len(R)==22 and sum(r[4]-r[3]for r in R)==438
W={(h,i,a,z):(c,n,l,r)for h,i,c,a,z,l,r,n in R};assert len(W)==22
p=json.loads(prior);assert p['through']==2640 and p['offsetNamespaces']['extracted']==6322631 and p['offsetNamespaces']['header2Outside']==38985
assert sum(p['counts'].values())==2861
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"bytes":438,"maskShiftTests":88,"shiftTests":88,"terminal16":1,"width16":13,"width20":8,"windows":22}
assert N['counts']=={"bytes":6993,"maskShiftTests":720,"shiftTests":720,"terminal16":21,"terminal20":1,"width16":157,"width20":1,"windows":181}
assert len(O['rows'])==22 and len(N['rows'])==180 and not O['refused']and len(N['refused'])==1
assert not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert not any(r[-1]for r in O['shifted']+N['shifted']+O['maskShifted']+N['maskShifted'])
assert all(r[-1]=='terminalFrame'for r in N['refused'])
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
for h,i,c,n,hs,q,a,z,d,kind,fields in O['rows']:
    key=h,i,a,z;assert key in W and key not in used and W[key][:2]==(c,n)
    used.add(key);last=0
    for x,y,k in fields:
        assert last<=x<y<=z-a;last=y
        label='headerLongString.externalBridgeBoundedEmptyCString'if k=='emptyCString'else 'headerLongString.externalBridgeZeroBandUnknown'
        counts[label]+=y-x;delta[h,i].append([a+x,a+y,label,2641,'plain']);proposal.append([h,i,a+x,a+y,label,'outside',[kind,a,z,hs,d]])
assert used==set(W)and len(proposal)==54
assert counts=={'headerLongString.externalBridgeZeroBandUnknown':153,'headerLongString.externalBridgeBoundedEmptyCString':4}
left=dict(p['offsetNamespaces']);left['header2Outside']-=157;left['extracted']-=157
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['Definition']+=2861
ledger=dict(p,through=2641,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+1304,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2640/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2567/original.json.xz':'032d8c5d3c6f9d3784d2ebe2ef2c882a136d3973a4d645458536b7be836b9a2d','EXP2567/net.json.xz':'bc8820d0e5a3f76a1525595ab1b01b711aee6f0ae6bae843e806b96af4e0ff0a','EXP2568/original.json.xz':'22375747b9f24efb2ceb4cfdb3f8caec03bcc4b1b51eaa9c7a287f6873950b88','EXP2568/net.json.xz':'2d0136b7c8ae357079a013d1704650ccbd69233ad211a5668078d7303b738bbd','Header2 remaining rank through EXP2640':'368df47ac3ae7dcc3e79cd2fd4298e93ab6f00770a9b0ced95f0ce9c094ce082'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
