"""Join the simple Header2 external-shaped record to existing stamp-gap strings."""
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
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568):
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
    if (l,r) in [('headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32'),('headerLog.fileDefinitionString','headerLog.secondCountedCStringUnknownRole'),('headerLog.secondCountedCStringUnknownRole','headerStamp.prePairModelStampsWord0CopyLE32')]:
        R[h,i].append((c,a,z))
assert sum(map(len,R.values()))==235
assert O['counts']=={"exactBoundary":166,"externalRead":166,"finalNonempty":103,"inlineStrings":381,"nonemptyFinalInAgreement":103,"stringShiftMatches":0,"stringShiftTests":2188}
assert N['counts']=={"exactBoundary":748,"externalRead":751,"externalRefused":6,"finalNonempty":65,"inlineMismatch":3,"inlineStrings":896,"nonemptyFinalInAgreement":65,"stringShiftMatches":0,"stringShiftTests":6576}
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='41d946b85462242dc9f7b3cda56050a3cb195baa90dc49fbd7c2a68f6059dfa2'
assert oldCount==20469 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'






s27=json.loads(get(2527));known={(h,i,a,z):k for h,i,j,rr in s27['extractedDelta']for a,z,k,*_ in rr}
assert len(known)==640
previousLinks={(h,i,a,z)for h,i,a,z,k,role in p['existingStringLinks']}
assert len(previousLinks)==65
links=[]
for h,c,i,lo,s,e,hi,inline,a0,z0,pair,handle,decl in O['rows']:
    assert s==lo+2 and e+3==hi and decl[1]<lo and z0<pair
    for a,z in [*inline,[a0,z0]]:
        k=known[h,i,a,z]
        assert (h,i,a,z) not in previousLinks
        links.append([h,i,a,z,k,'simpleExternalShapedRecord'])
assert len(O['rows'])==166 and len(links)==547 and len({tuple(q[:4])for q in links})==547
assert len(previousLinks|{tuple(q[:4])for q in links})==612
left=dict(p['offsetNamespaces']);assert left['extracted']==6450903 and left['header2Outside']==45896
ledger=dict(through=2569,offsetNamespaces=left,extractedDelta=[],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts={},
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Header2':18078},priorOverlaySpanCount=oldCount,
            existingStringLinks=sorted(links))
for k in ('EXP186/atlas.json.xz','EXP1475/third-header-stamp.json.xz','EXP210/header_logs.py','EXP191/manager.py','EXP330/external_document_spans.py'):
    pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(links),pins=pins),sort_keys=True,separators=(',',':')))
