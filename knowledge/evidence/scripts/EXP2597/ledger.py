"""Audit independently checked zero runs after corroborated header times."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,subprocess,sys

S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N=json.loads(lzma.decompress(base64.b64decode(d['net'])))
    def get(n):return d['prior'][str(n)].encode()
else:
    D=Path(sys.argv[2]).resolve()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
modelcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Config-N-ModelHeader':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==53261\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
H=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))['rows']
M=json.loads(subprocess.check_output([sys.executable,'-B','-c',modelcmd,str(S),'rank'],timeout=180))['rows']
assert digest(json.dumps(H,separators=(',',':')).encode())=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'
assert digest(json.dumps(M,separators=(',',':')).encode())=='acc5a6a22cebefc56e2c42179611adc2f9e484ece1e4901ebed4b34cd1d242e3'
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in H+M:R[h,i].append((a,z,k,n))
assert O['counts']=={"runMatches":129,"runTests":129,"scopes":127}
assert N['counts']=={"runMatches":370,"runTests":427,"scopes":390}
assert len(O['rows'])==127 and len(N['rows'])==390
pins={}
oldCount=0;oldBytes=0
spent=defaultdict(list);overlay=defaultdict(list)
def check(h,i,a,z):
    global oldCount,oldBytes
    if (h,i) in R:spent[h,i].append((a,z))
    assert a<z
    oldCount+=1;oldBytes+=z-a
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    k=f'EXP{n}/proposal.json';b=(S/k).read_bytes();pins[k]=digest(b)
    for h,i,a,z,*_ in json.loads(b):check(h,i,a,z)
previous=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586,2587,2588,2589,2590,2591,2592,2593,2594,2595,2596):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,k,e,old in rr:
            check(h,i,a,z)
            if(h,i)in R:overlay[h,i].append((a,z,k,n))
assert previous=='d71e99dabab243cecd800346e252e1b0f539a0800e86483f4868363dcc464af4'
assert oldCount==27585 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
originalRuns={(w,l,r):(n,m)for w,l,r,n,m in O['runPasses']}
netRuns={(w,l,r):(n,m)for w,l,r,n,m in N['runPasses']}
assert len(originalRuns)==14 and all(n==m>0 for n,m in originalRuns.values())
assert len(netRuns)==11
accepted={key for key,(n,m)in netRuns.items()if n==m>0 and key in originalRuns}
assert len(accepted)==4
if sys.argv[2]=='--stdin':eqRaw=base64.b64decode(d['equalOriginal'])
else:eqRaw=(S/'EXP2592/original.json.xz').read_bytes()
assert digest(eqRaw)=='2c4e113bb55e5041a5b1485f068389c30bff43ee1e081d19893cba3a796fd2d1'
pins['EXP2592/original.json.xz']=digest(eqRaw)
equal={(h,i):(c,n,hs,rr[0][0])for h,c,i,n,hs,rr in json.loads(lzma.decompress(eqRaw))['rows']if len(rr)==1}
delta=defaultdict(list);proposal=[];counts=Counter();byRole=Counter()
def bounds(h,i,a,z):
    rr=[(l,r,role,n)for l,r,role,n in R[h,i]if l<=a<z<=r]
    return rr[0]if len(rr)==1 and not any(a<v and u<z for u,v in spent[h,i])else None
def add(h,i,a,z,k,b,source):
    assert not any(a<v and u<z for u,v,*_ in delta[h,i])
    l,r,role,n=b
    delta[h,i].append([a,z,k,2597,'plain']);proposal.append([h,i,a,z,k,'outside',[l,r],source]);counts[k]+=z-a;byRole[role]+=z-a
for h,i,c,n,hs,at,w,e,rr in O['rows']:
    assert len(rr)==sum(k[0]==w for k in originalRuns)and at+4+w==n
    for l,r,ok in rr:
        assert ok and (w,l,r)in originalRuns
        if(w,l,r)not in accepted:continue
        a,z=at+4+l,at+4+r
        assert (at,at+4,'headerTail.corroboratedUnixSecondsLE32',e)in overlay[h,i]
        b=bounds(h,i,a,z);assert b and b[2:] ==('Header2',n)
        add(h,i,a,z,'headerTail.prefixZeroBandUnknown',b,[w,l,r,e])
        if(h,i)not in equal:continue
        c0,n0,d0,j=equal[h,i];assert(c,n,hs)==(c0,n0,d0)
        b=bounds(h,j,a,z)
        if b is None or not any(u==at and v==at+4 and k=='headerArchiveCopy.corroboratedUnixSecondsLE32'for u,v,k,e0 in overlay[h,j]):continue
        assert b[2:]==('Config-N-ModelHeader',n)
        add(h,j,a,z,'headerArchiveCopy.zeroBandUnknown',b,[i,hs,w,l,r])
assert len(proposal)==47 and sum(counts.values())==262 and len({r[0]for r in proposal})==37
assert byRole=={'Header2':162,'Config-N-ModelHeader':100}
left=dict(p['offsetNamespaces']);assert left['extracted']==6390842 and left['header2Outside']==39431 and left['modelHeaderOutside']==32916
left['extracted']-=262;left['header2Outside']-=162;left['modelHeaderOutside']-=100
ledger=dict(through=2597,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Header2':24543,'Config-N-ModelHeader':20345,'Definition':22540},priorOverlaySpanCount=oldCount)
for n,pair in zip((2529,2530),zip(O['priorProofSHA256'],N['priorProofSHA256'])):
    for mode,expected in zip(('original','net'),pair):
        k=f'EXP{n}/{mode}.json.xz'
        if sys.argv[2]!='--stdin':assert digest((S/k).read_bytes())==expected
        pins[k]=expected
for k in ('EXP186/atlas.json.xz',):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
