"""Audit fixed opaque CMgr root-prefix patterns around checked zero bands."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2645/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2646)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==34213 and nb==304476 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==429876 and digest(enc(remaining))=='78b262b1dbc262c158880c3838a6f5a90fa7ec4bbbb8905362f051b6d1367334'
    J=collections.defaultdict(list)
    for h,i,c,n,hs,k,a,z,d,m,fields in json.loads(lzma.decompress(P[0]))['rows']:J[h,i].extend((u,v)for u,v in fields)
    selected=[q for q in remaining if any(q[3]<v and u<q[4]for u,v in J[q[0],q[1]])]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='4c1cc9ed24df5542df9e2ba89b43711d80ac0b5852658c0ff6d160e37ca385b0'
assert tuple(map(digest,P))==('ce70d39a6479a5b5718de34ae75418ea95b0cacb140b217adda2d38e0c4074ed','10bfbd690ef3e2980760956cd0f7bb137dbacd49f20db534f7d7902d9deea6cd')
assert digest(scope)=='bba6e4f3fe23371d752e2c360284314437564e67578d3d07a22ff12058b33f29'
raw=lzma.decompress(scope);assert digest(raw)=='716b3975ed0b149d439be4e5997a24f64e63508a19ece54f22c9569d0eee7d95'
R=json.loads(raw);assert len(R)==675 and sum(r[4]-r[3]for r in R)==3197
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n in R:W[h,i].append((a,z,c,n,l,r))
p=json.loads(prior);assert p['through']==2645 and p['offsetNamespaces']['extracted']==6320221 and p['offsetNamespaces']['cmgrOutside']==429876
assert sum(p['counts'].values())==27
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"firstShiftTests":564,"firstWindows":141,"secondShiftTests":712,"secondWindows":178}
assert N['counts']=={"firstShiftTests":1672,"firstWindows":418,"secondShiftTests":3532,"secondWindows":883}
assert len(O['rows'])==319 and len(N['rows'])==1301 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert O['completeHashes']==N['completeHashes']and O['maskedHashes']==N['maskedHashes']
assert not any(r[-1]for r in O['shifted']+N['shifted'])
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
labels={'first':'cmgrStart.fixedRootPrefixPatternUnknown','second':'cmgrStart.fixedMaskedPrefixPatternUnknown'}
for h,i,c,n,hs,k,a,z,d,m,fields in O['rows']:
    assert z-a==18
    assert fields==([[a+9,a+14]]if k=='first'else[[a,a+3],[a+6,a+14],[a+16,a+18]])
    for u,v in fields:
        covers=[r for r in W[h,i]if r[0]<v and u<r[1]]
        assert len(covers)==1
        s,t,cc,nn,l,r=covers[0];assert s<=u<v<=t and(cc,nn)==(c,n)
        used.add((h,i,s,t));label=labels[k];counts[label]+=v-u;delta[h,i].append([u,v,label,2646,'plain']);proposal.append([h,i,u,v,label,'outside',[k,a,z,hs,m]])
assert len(used)==675 and len(proposal)==675
assert counts=={'cmgrStart.fixedRootPrefixPatternUnknown':705,'cmgrStart.fixedMaskedPrefixPatternUnknown':2314}
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=3019;left['extracted']-=3019
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['Header2']+=27
ledger=dict(p,through=2646,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+9,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2645/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2611/original.json.xz':'4b06b4420d9e1978b074a7b032a41cc6568d273dd82837c48bc509a8ccd5957d','EXP2611/net.json.xz':'6cf723e203d6599b668a02bdc52db2a44435452cfaae7abf857a1f0d529c8d42','CMgr remaining rank through EXP2645':'78b262b1dbc262c158880c3838a6f5a90fa7ec4bbbb8905362f051b6d1367334'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
