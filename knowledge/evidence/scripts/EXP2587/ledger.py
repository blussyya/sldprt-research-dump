"""Audit the four-byte guarded words in checked CusProps ordinal lists."""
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
R={(h,i):(c,a,z,n)for h,i,c,a,z,l,r,n,k in rank}
assert len(R)==163 and all(a==0 and z==n for c,a,z,n in R.values())
assert O['counts']=={"archives":28,"shiftedPairAndCStringMatches":0,"shiftedPairMatches":0,"shiftedTests":1928,"slots":482}
assert N['counts']=={"archives":45,"shiftedPairAndCStringMatches":0,"shiftedPairMatches":0,"shiftedTests":4928,"slots":1232}
assert O['markerCounts']=={"9":24,"11":278,"41":68,"43":112}
assert N['markerCounts']=={"9":36,"11":1196}
pins={}
oldCount=0;oldBytes=0
spent=defaultdict(list);typed=defaultdict(dict)
def check(h,i,a,z):
    global oldCount,oldBytes
    if (h,i) in R:spent[h,i].append((a,z))
    assert a<z
    oldCount+=1;oldBytes+=z-a
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    k=f'EXP{n}/proposal.json';b=(S/k).read_bytes();pins[k]=digest(b)
    for h,i,a,z,*_ in json.loads(b):check(h,i,a,z)
previous=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,k0,*_ in rr:
            check(h,i,a,z)
            if(h,i)in R:typed[h,i][a,z]=k0
assert previous=='8e945960ff154e8b62fdb0dfe803b466c9184f0ae2ea13a335189bb59154f2c5'
assert oldCount==24535 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['cusPropsRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,n,sha,at,begin,bound,count,fields in O['rows']:
    assert R[h,i]==(c,0,n,n) and len(fields)==count
    assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    for l,z,k in fields:
        assert k=='cusProps.guardedNameLeadWordUnknownLE32'and z==l+4 and begin<=l<z<=bound<=n
        assert typed[h,i][l-4,l]=='cusProps.checkedPropertyOrdinalLE32'
        assert sum(x==z and v>z and k0=='cusProps.exactUserDefinedPropertyNameCString'for(x,v),k0 in typed[h,i].items())==1
        assert not any(l<v and u<z for u,v in spent[h,i])and not any(l<v and u<z for u,v,*_ in delta[h,i])
        delta[h,i].append([l,z,k,2587,'plain']);proposal.append([h,i,l,z,k,'outside',[l,z]]);counts[k]+=z-l
assert len(O['rows'])==28 and len(proposal)==482 and sum(counts.values())==1928
left=dict(p['offsetNamespaces']);assert left['extracted']==6414785 and left['cusPropsOutside']==21706
left['extracted']-=1928;left['cusPropsOutside']-=1928
ledger=dict(through=2587,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Config-N-ModelHeader':19685},priorOverlaySpanCount=oldCount)
for mode in ('original','net'):
    k=f'EXP2535/{mode}.json.xz'
    expected={'original':'75904fab6fabe39bd6cb588f1471a33054410cec3fc8757a9668537229843ce3','net':'77c27e45bb659c766341d4e97d7b76f7d0ddc6a9e0a00d0b4f659700dd226062'}[mode]
    if sys.argv[2]!='--stdin':assert digest((S/k).read_bytes())==expected
    pins[k]=expected
for k in ('EXP186/atlas.json.xz','EXP191/manager.py'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
