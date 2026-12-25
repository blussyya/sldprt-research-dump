"""Audit exact same-file earlier/later 46-byte clock-prefix copy extents."""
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
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2648/ledger.json').read_bytes()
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
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2649)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==35422 and nb==309453 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==424899 and digest(enc(remaining))=='9c11387957f6aed5897fa62ab737d17177034e36907be30cc680acc386ee943c'
    J={(h,i):(a,z)for h,i,c,n,hs,a,z,at,t,ranges in json.loads(lzma.decompress(P[0]))['rows']}
    selected=[q for q in remaining if(q[0],q[1])in J and J[q[0],q[1]][0]<=q[3]<q[4]<=J[q[0],q[1]][1]]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='5a8b791e0c59cecd1e98ee11291673af6194919f2c8c42b054f468804864f493'
assert tuple(map(digest,P))==('411bd397522220add61043c807cc29c109fab8f1c71aa2b8fe54c89efba07f06','5a367205f41af5c89e2e7edb3f3c51354536f81fbcdf7fe821f2345cce6a0b4e')
assert digest(scope)=='f589a8bed1bec3aefc9104d3e83c4b6bc8a0053d22303e1fba3f36603e529db2'
raw=lzma.decompress(scope);assert digest(raw)=='583a0860b5a2d5eb1e7a5d05a3ef07bc653119a11f0c342930506b893a49a972'
R=json.loads(raw);assert len(R)==356 and sum(r[4]-r[3]for r in R)==890
p=json.loads(prior);assert p['through']==2648 and p['offsetNamespaces']['extracted']==6315244 and p['offsetNamespaces']['cmgrOutside']==424899
assert sum(p['counts'].values())==178
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"full54Match":177,"fullMatch":177,"maskShiftTests":712,"maskedMatch":178,"shiftTests":712,"windows":178}
assert N['counts']=={"full54Match":883,"fullMatch":883,"maskShiftTests":3532,"maskedMatch":883,"shiftTests":3532,"windows":883}
assert O['commonBands']==[[0,32],[33,46]] and N['commonBands']==[[0,46]]
assert len(O['rows'])==178 and len(N['rows'])==883 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
assert len(O['refused'])==1 and O['refused'][0][-1]==[32]and not N['refused']
assert not any(O['shifted'].values())and not any(N['shifted'].values())and not any(O['maskShifted'].values())and not any(N['maskShifted'].values())
W={(h,i):(c,n,hs,a,z,at,t,ranges)for h,i,c,n,hs,a,z,at,t,ranges in O['rows']}
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];refused=[]
k='cmgrStart.laterClockPrefixExactByteCopy'
for h,i,c,u,v,l,r,n in R:
    cc,nn,hs,a,z,at,t,ranges=W[h,i];assert(c,n)==(cc,nn)and z-a==46 and t-at==46 and a<=u<v<=z
    if not any(a+x<=u<v<=a+y for x,y in ranges):
        refused.append([h,i,c,u,v,a,at]);continue
    counts[k]+=v-u;delta[h,i].append([u,v,k,2649,'plain']);proposal.append([h,i,u,v,k,'outside',[at+u-a,at+v-a,hs]])
assert len(proposal)==355 and counts=={k:889}
assert len(refused)==1 and refused[0][0]==O['refused'][0][0]and refused[0][3:5]==[133,134]
left=dict(p['offsetNamespaces']);left['cmgrOutside']-=889;left['extracted']-=889
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CMgr']+=178
ledger=dict(p,through=2649,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+178,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2648/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2648/original.json.xz':'107b93d58f97925e8eeaaabdebe9e40c829e900970b13c5529f1d5d18f29a303','EXP2648/net.json.xz':'fcbd1faa0cbd1b4ee21198fd37058748927914664e5f79d215cea2905b44a96e','CMgr remaining rank through EXP2648':'9c11387957f6aed5897fa62ab737d17177034e36907be30cc680acc386ee943c'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
