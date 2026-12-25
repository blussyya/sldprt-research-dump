"""Audit remaining lead and trailer words around independently witnessed CusProps names."""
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
assert O['counts']=={"checkedStreams":163,"configurationNames":22,"documentNames":727,"names":749,"shiftMatches":0,"shiftTests":2996}
assert N['counts']=={"checkedStreams":350,"configurationNames":120,"documentNames":1892,"names":2012,"shiftMatches":0,"shiftTests":8048}
assert O['markerCounts']=={"9":161,"11":391,"41":79,"43":112,"73":6}
assert N['markerCounts']=={"9":340,"11":1672}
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586,2587,2588,2589,2590,2591,2592,2593,2594,2595,2596,2597):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,k0,*_ in rr:
            check(h,i,a,z)
            if(h,i)in R:typed[h,i][a,z]=k0
assert previous=='7feac13da563c2d7868cf55077dbc2c5fa57b0ee39c674bd36f902871cdf26d7'
assert oldCount==27632 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['cusPropsRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,n,sha,fields in O['rows']:
    assert R[h,i]==(c,0,n,n)
    for a,z,kind in fields:
        expected={'document':'cusProps.exactUserDefinedPropertyNameCString','configuration':'cusProps.exactConfigurationPropertyNameCString'}[kind]
        assert typed[h,i][a,z]==expected
        for l,r,k in((a-4,a,'cusProps.guardedNameLeadWordUnknownLE32'),(z,z+4,'cusProps.guardedNameTrailingZeroWordUnknown')):
            assert 0<=l<r<=n
            if any(l<v and u<r for u,v in spent[h,i]):continue
            assert not any(l<v and u<r for u,v,*_ in delta[h,i])
            delta[h,i].append([l,r,k,2598,'plain']);proposal.append([h,i,l,r,k,'outside',[a,z,expected]]);counts[k]+=r-l
assert len(O['rows'])==45 and len(proposal)==144 and sum(counts.values())==576 and len({r[0]for r in proposal})==32
assert counts=={'cusProps.guardedNameLeadWordUnknownLE32':164,'cusProps.guardedNameTrailingZeroWordUnknown':412}
left=dict(p['offsetNamespaces']);assert left['extracted']==6390580 and left['cusPropsOutside']==18874
left['extracted']-=576;left['cusPropsOutside']-=576
ledger=dict(through=2598,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Header2':24705,'Config-N-ModelHeader':20445},priorOverlaySpanCount=oldCount)
for n,pair in zip((2534,2539),zip(O['priorProofSHA256'],N['priorProofSHA256'])):
    for mode,expected in zip(('original','net'),pair):
        k=f'EXP{n}/{mode}.json.xz'
        if sys.argv[2]!='--stdin':assert digest((S/k).read_bytes())==expected
        pins[k]=expected
for k in ('EXP186/atlas.json.xz','EXP191/manager.py'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
