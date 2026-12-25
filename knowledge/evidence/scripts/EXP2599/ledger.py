"""Audit exact paired CMgr document strings against independently typed header metadata."""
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:
    if(l,r)==('managerObjects.configurationString','managerCreationList.creationListClass'):R[h,i].append((c,a,z,n))
assert len(R)==88
assert O['counts']=={"boundedCandidates":80,"candidatesWithPairedHeaderSource":32,"files":88,"filesWithPairedHeaderSource":22,"headerPairCopies":8,"headerShiftTests":32,"headerShiftedMatches":0,"literalSources":88,"otherNamedScopePair":0,"pairedHeaderSources":32}
assert N['counts']=={"boundedCandidates":2552,"candidatesWithPairedHeaderSource":1196,"files":1000,"filesWithPairedHeaderSource":198,"headerPairCopies":86,"headerShiftTests":344,"headerShiftedMatches":0,"literalSources":876,"otherNamedScopePair":0,"pairedHeaderSources":270,"scopeRefused":10}
assert len(O['headerPairs'])==8 and len(N['headerPairs'])==86
assert not O['rows'] and not N['rows'] and not O['otherScope'] and not N['otherScope']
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586,2587,2588,2589,2590,2591,2592,2593,2594,2595,2596,2597,2598):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,k0,*_ in rr:
            check(h,i,a,z)
            if(h,i)in R:typed[h,i][a,z]=k0
assert previous=='42f454550cc5567a89a627c920b31cd13bd72cddc9b82168110b3f5e256486b4'
assert oldCount==27776 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['cmgrRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,n,hs,a,stop,left,fields,sources in O['headerPairs']:
    bounds=[(lo,hi)for cc,lo,hi,nn in R[h,i]if cc==c and nn==n and lo<=a<stop<=hi]
    assert len(bounds)==1 and len(fields)==2 and len(sources)==1
    source=sources[0]
    assert source[5] in(2567,2570,2581,2585,2586)
    for (l,r),k,(sl,sr) in zip(fields,('cmgrExternalCopy.headerPairedPathCString','cmgrExternalCopy.headerPairedBasenameCString'),((source[1],source[2]),(source[3],source[4]))):
        assert a<=l<r<=stop and r-l==sr-sl
        assert not any(l<v and u<r for u,v in spent[h,i])and not any(l<v and u<r for u,v,*_ in delta[h,i])
        delta[h,i].append([l,r,k,2599,'plain']);proposal.append([h,i,l,r,k,'outside',list(bounds[0]),[source[0],sl,sr,source[5],source[6]]]);counts[k]+=r-l
assert len(proposal)==16 and sum(counts.values())==1772 and len({r[0]for r in proposal})==8
left=dict(p['offsetNamespaces']);assert left['extracted']==6390004 and left['cmgrOutside']==468187
left['extracted']-=1772;left['cmgrOutside']-=1772
ledger=dict(through=2599,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':84242},priorOverlaySpanCount=oldCount)
for exp,pair in zip((2567,2570,2581,2585,2586),zip(O['priorProofSHA256'],N['priorProofSHA256'])):
    for mode,expected in zip(('original','net'),pair):
        k=f'EXP{exp}/{mode}.json.xz'
        if sys.argv[2]!='--stdin':assert digest((S/k).read_bytes())==expected
        pins[k]=expected
for k in ('EXP186/atlas.json.xz','EXP191/manager.py','EXP330/external_document_spans.py'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
