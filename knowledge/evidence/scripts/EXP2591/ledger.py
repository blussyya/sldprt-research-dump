"""Audit first Header2 external metadata outside the recovered stamp-pair fields."""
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
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'
R={}
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='Header2'
    if(l,r)in(('headerLog.fileDefinitionString','<end>'),('headerLog.fileDefinitionString','headerStamp.modelStampsWord8CopyLE32')):
        assert(h,i)not in R
        R[h,i]=(c,a,z,n)
assert len(R)==19
assert O['counts']=={"boundAndFieldExtentsEqual":3,"checkedFirstExternal":5,"externalRefused":3,"finalNonempty":4,"inlineStrings":11,"leadRefused":1,"nonemptyInline":0,"read":9,"sameFileNumberedCandidate":3,"stringCandidate":8,"stringShiftMatches":0,"stringShiftTests":84,"tagShiftMatches":0,"tagShiftTests":20,"typedPriorReferences":362,"wholeStreamDigestEqual":3}
assert N['counts']=={"checkedFirstExternal":1,"finalNonempty":0,"headerRefused":8,"inlineStrings":0,"leadRefused":19,"nonemptyInline":0,"read":28,"stringCandidate":1,"stringShiftTests":8,"tagShiftMatches":0,"tagShiftTests":4,"typedPriorReferences":260}
assert len(O['refused'])==3 and not N['refused'] and len(O['numberedJoin'])==3 and not N['numberedJoin']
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586,2587,2588,2589,2590):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='8a70191119b14cc9d81d6837f504188ee212ac43262393ea4fb434979245333a'
assert oldCount==25881 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['header2RankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,cfg,n,sha,a,hi,u,stop,handle,refs,fields in O['rows']:
    assert R[h,i]==(c,a,hi,n)
    assert fields[:3]==[[a,a+2,'headerLog.localCStringHandleTagLE16'],[a+2,u,'headerLog.opaqueUnicodeCString'],[u,u+3,'headerLog.externalStringTrailerUnknown']]
    assert len(fields)>=4 and fields[-1][1]==stop and all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    for l,z,k in fields:
        assert a<=l<z<=stop<=hi and not any(l<v and u0<z for u0,v in spent[h,i])and not any(l<v and u0<z for u0,v,*_ in delta[h,i])
        delta[h,i].append([l,z,k,2591,'plain']);proposal.append([h,i,l,z,k,'outside',[a,hi]]);counts[k]+=z-l
assert len(O['rows'])==5 and len(proposal)==31 and counts==O['mapped'] and sum(counts.values())==299
left=dict(p['offsetNamespaces']);assert left['extracted']==6403629 and left['header2Outside']==41674
left['extracted']-=299;left['header2Outside']-=299
ledger=dict(through=2591,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':83666},priorOverlaySpanCount=oldCount)
for n,pair in ((2530,('320ed2a2e7525dc9ede771ad66eac7ef3c18a341d1e7233661a98d8579440efa','eddba20664882f56a2fb6be0985977715def03039e56d4c17446b4473f378e19')),(2584,('708bcf0572efcf52d6243c5472943d42caf5d4b24e3664005efe4b8ac81ab849','34dbc95e08934710fd93e53504aad441e33b96bb7a2cf6e8faa2cf2737a63a74'))):
    for mode,expected in zip(('original','net'),pair):
        k=f'EXP{n}/{mode}.json.xz'
        if sys.argv[2]!='--stdin':assert digest((S/k).read_bytes())==expected
        pins[k]=expected
for k in ('EXP186/atlas.json.xz','EXP1475/third-header-stamp.json.xz','EXP191/manager.py','EXP210/header_logs.py','EXP330/external_document_spans.py'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
