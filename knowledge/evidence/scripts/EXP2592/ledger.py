"""Audit scoped metadata copies between byte-identical header streams."""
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
assert O['counts']=={"files":166,"matchingFiles":125,"matchingPairs":125,"multipleMatchingNumbered":0,"numberedStreams":170,"sameLengthNotEqual":12}
assert N['counts']=={"files":351,"matchingFiles":333,"matchingPairs":333,"multipleMatchingNumbered":0,"numberedStreams":354,"sameLengthNotEqual":1}
assert len(O['rows'])==125 and len(N['rows'])==333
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586,2587,2588,2589,2590,2591):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,k,e,old in rr:
            check(h,i,a,z)
            if(h,i)in R:overlay[h,i].append((a,z,k,n))
assert previous=='4b8af464b501be27540c4dadbe48f4a0c54c36f4895d4f32d745f2522b57d9de'
assert oldCount==25912 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
allowed={
'headerLog.secondCountedUnicodeCStringUnknownRole','headerLog.externalShapeFinalCStringUnknownRole','headerLog.externalShapeInlineCStringUnknownRole','headerLog.prePairCountedUnicodeCStringUnknownRole','headerLog.localCStringHandleTagLE16','headerLog.opaqueUnicodeCString','headerLog.externalStringTrailerUnknown',
'headerLongString.copiedCStringHandleClassTagBits','headerLongString.firstStringTrailerUnknown','headerLongString.lastStringTrailerUnknown','headerLongString.moCStringHandleClassReferenceLE16','headerLongString.pairedPartPathCString','headerLongString.moExtObjectClassTagLocalMatchLE16',
'headerVariant.firstExternalFinalCStringUnknownRole','headerVariant.firstExternalInlineEmptyCString','headerVariant.lastStringTrailerUnknown','headerVariant.laterCStringUnknownRole','headerVariant.moCStringHandleClassReferenceLE16','headerVariant.moCStringHandleClassTagLocalMatchLE16','headerVariant.moExtObjectClassTagLocalMatchLE16','headerVariant.pairedPartBasenameCString','headerVariant.pairedPartPathCString','headerVariant.secondCStringUnknownRole','headerVariant.variantTrailerUnknown','headerVariant.emptyPathLikeCStringUnknownRole',
'modelHeader.localCStringHandleTagLE16','modelHeader.localCStringHandleTagMatchLE16','modelHeader.localExternalClassTagMatchLE16','modelHeader.opaqueUnicodeCString','modelHeader.externalStringTrailerUnknown','modelHeader.pairedPartPathCString','modelHeader.pairedPartBasenameCString'}
delta=defaultdict(list);proposal=[];counts=Counter();byRole=Counter()
for h,c,i,n,hs,equal in O['rows']:
    assert len(equal)==1
    for j,cfg in equal:
        for src,dst in ((i,j),(j,i)):
            for a,z,k,e in overlay[h,src]:
                if k not in allowed:continue
                bounds=[(l,r,role,size)for l,r,role,size in R[h,dst]if l<=a<z<=r]
                if len(bounds)!=1 or any(a<v and u<z for u,v in spent[h,dst]):continue
                l,r,role,size=bounds[0]
                assert size==n and all(m==n for u,v,k0,m in R[h,src])
                assert not any(a<v and u<z for u,v,*_ in delta[h,dst])
                tail=k.split('.',1)[1]
                if tail=='prePairCountedUnicodeCStringUnknownRole':tail='opaqueUnicodeCString'
                label='headerArchiveCopy.'+tail
                delta[h,dst].append([a,z,label,2592,'plain'])
                proposal.append([h,dst,a,z,label,'outside',[l,r],[src,k,e,hs]])
                counts[label]+=z-a;byRole[role]+=z-a
assert len(proposal)==60 and sum(counts.values())==2031 and len({r[0]for r in proposal})==8
assert byRole=={'Header2':1939,'Config-N-ModelHeader':92}
left=dict(p['offsetNamespaces']);assert left['extracted']==6403330 and left['header2Outside']==41375 and left['modelHeaderOutside']==33576
left['extracted']-=2031;left['header2Outside']-=1939;left['modelHeaderOutside']-=92
ledger=dict(through=2592,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Header2':22599},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz',):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
