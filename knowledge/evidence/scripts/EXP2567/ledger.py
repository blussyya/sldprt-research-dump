"""Check the distinct paired Header2 part path and basename."""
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
    prev={}
    for x in d['groups']:prev.update(json.loads(lzma.decompress(base64.b64decode(x))))
    def get(n):
        if n in(2546,2547,2548):return d['ledger'+str(n)].encode()
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566):
            v=json.loads(lzma.decompress(base64.b64decode(d['ledger'+str(n)+'B64'])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        if n>=2534:
            v=json.loads(lzma.decompress(base64.b64decode(d[str(n)])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        return prev['ledger'+str(n)].encode()
else:
    D=Path(sys.argv[2]).resolve()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nsel=[q for q in raw if q[5:7]==['headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32']]\nassert len(sel)==155 and sum(q[4]-q[3]for q in sel)==11790\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180))
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='Header2'
    if l=='headerLog.fileDefinitionString' and r=='headerStamp.prePairModelStampsWord0CopyLE32':
        R[h,i].append((c,a,z))
assert sum(map(len,R.values()))==155
assert O['counts']=={"countedBytes":1504,"emptyFinalExternalString":16,"emptyInlineStrings":43,"externalRead":22,"firstStringRefused":7,"headersRead":155,"inlineStrings":43,"longShape":29,"priorTypedReferences":2345,"priorUniqueStamp":155,"simpleShape":126}
assert N['counts']=={"countedBytes":11272,"emptyFinalExternalString":183,"emptyInlineStrings":234,"externalRead":184,"firstStringRefused":3,"headerRefused":8,"headersRead":1000,"inlineStrings":236,"longShape":187,"noPriorUniqueStamp":48,"priorTypedReferences":33919,"priorUniqueStamp":944,"simpleShape":757}
assert O['typed']=={"firstHandlePartSuffix":11,"immediateClassMatch":22,"immediateExactBasename":0,"immediateNormalizedBasename":11,"interveningGapMax":210,"interveningGapMin":66,"laterEqualsFinalString":0,"laterEqualsFirstHandle":0,"laterEqualsSecondHandle":0,"laterNormalizedBasename":0,"laterSameTag":22,"literalDeclarations":176,"pathBytes":2920,"pathEqualsFirst":0,"pathEqualsImmediate":0,"pathEqualsLater":0,"pathNamePair":22,"pathNormalizedFirst":0,"pathNormalizedImmediate":0,"pathOffsetMax":74,"pathOffsetMin":20,"pathShiftMatches":0,"pathShiftTests":88,"pathTagShiftMatches":0,"pathTagShiftTests":132,"priorTypedReferences":2345,"priorWrongClass":0,"shiftRefMatches":0,"shiftRefTests":264,"wrongIndexMatches":0,"wrongIndexTests":88}
assert N['typed']=={"firstHandlePartSuffix":0,"immediateClassMatch":184,"immediateExactBasename":0,"immediateNormalizedBasename":0,"interveningGapMax":364,"interveningGapMin":24,"laterEqualsFinalString":0,"laterEqualsFirstHandle":0,"laterEqualsSecondHandle":0,"laterNormalizedBasename":0,"laterSameTag":184,"literalDeclarations":1472,"pathBytes":20690,"pathEqualsFirst":0,"pathEqualsImmediate":0,"pathEqualsLater":0,"pathNamePair":182,"pathNamePairRefused":2,"pathNormalizedFirst":0,"pathNormalizedImmediate":0,"pathOffsetMax":282,"pathOffsetMin":20,"pathShiftMatches":0,"pathShiftTests":728,"pathTagShiftMatches":1,"pathTagShiftTests":1092,"priorTypedReferences":33919,"priorWrongClass":0,"shiftRefMatches":0,"shiftRefTests":2208,"wrongIndexMatches":0,"wrongIndexTests":736}
pins={}
oldCount=0;oldBytes=0
spent=defaultdict(list)
def check(h,i,a,z):
    global oldCount,oldBytes
    if (h,i) in R:spent[h,i].append((a,z))
    assert a<z
    oldCount+=1;oldBytes+=z-a
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    k=f'EXP{n}/proposal.json';b=(S/k).read_bytes();pins[k]=digest(b)
    for h,i,a,z,*_ in json.loads(b):check(h,i,a,z)
previous=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='40eb90324c25857593bac6f870e47d693f033eab9865326c273a3bfea3d237e5'
assert oldCount==20403 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'




source=json.loads(get(2526))
old={(h,i,a,z):k for h,i,j,rr in source['extractedDelta'] for a,z,k,*_ in rr if k=='headerLog.prePairCountedUnicodeCStringUnknownRole'}
assert len(old)==22
delta=defaultdict(list);refinements=defaultdict(list);proposal=[];counts=Counter();refbytes=0
for h,c,i,lo,hi,stop,x,y,s,e,fields in O['rows']:
    assert (c,lo,hi) in R[h,i] and lo<stop<=x-2<x<y==s-2 and e+3==hi
    assert fields==[[x-2,x,'copiedCStringHandleClassTagBits'],[x,y,'pairedPartPathCString']]
    for a,z,k in fields:
        assert lo<=a<z<=hi and not any(a<v and u<z for u,v in spent[h,i]) and not any(a<v and u<z for u,v,*_ in delta[h,i])
        k='headerLongString.'+k
        delta[h,i].append([a,z,k,2567,'plain']);proposal.append([h,i,a,z,k,'outside',[lo,hi]]);counts[k]+=z-a
    prior=old.pop((h,i,s,e))
    assert prior=='headerLog.prePairCountedUnicodeCStringUnknownRole'
    assert [(a,z)for a,z in spent[h,i]if s<z and a<e]==[(s,e)]
    kind='headerLongString.pairedPartBasenameCString'
    refinements[h,i].append([s,e,kind,2567,prior]);proposal.append([h,i,s,e,kind,prior,2526,[x,y]])
    refbytes+=e-s
assert not old and len(O['rows'])==22 and len(proposal)==66 and refbytes==568 and counts=={'headerLongString.copiedCStringHandleClassTagBits':44,'headerLongString.pairedPartPathCString':2920}
left=dict(p['offsetNamespaces']);assert left['extracted']==6453911 and left['header2Outside']==48904
left['extracted']-=2964;left['header2Outside']-=2964
ledger=dict(through=2567,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Header2':15070},priorOverlaySpanCount=oldCount,
            semanticRefinements=[[h,i,None,rr]for(h,i),rr in sorted(refinements.items())],refinementBytes=refbytes)
for k in ('EXP186/atlas.json.xz','EXP1475/third-header-stamp.json.xz','EXP210/header_logs.py','EXP191/manager.py','EXP330/external_document_spans.py'):
    pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
