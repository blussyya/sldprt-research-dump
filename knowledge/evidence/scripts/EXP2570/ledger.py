"""Check the remaining Header2 external-shaped trailer variants."""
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
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569):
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
assert O['counts']=={"emptyPathLikeHandle":1,"firstEmptyInline":21,"firstFinalNonempty":0,"flag3HighByte":0,"flag5":7,"headersRead":155,"immediateClassMatch":7,"laterSameTag":7,"longShape":29,"mappedBytes":1710,"pathPairs":6,"priorTypedReferences":642,"priorUniqueStamp":155,"rangeCount":91,"secondExternalAndStampGapAgreement":7,"secondExternalRead":7,"simpleShape":126,"stringShiftMatches":0,"stringShiftTests":196,"variantRows":7}
assert N['counts']=={"emptyPathLikeHandle":0,"firstEmptyInline":5,"firstFinalNonempty":0,"flag3HighByte":3,"flag5":0,"headerRefused":8,"headersRead":1000,"immediateClassMatch":3,"laterSameTag":3,"longShape":187,"mappedBytes":626,"noPriorUniqueStamp":48,"pathPairs":3,"priorTypedReferences":425,"priorUniqueStamp":944,"rangeCount":35,"secondExternalAndStampGapAgreement":3,"secondExternalRead":3,"simpleShape":757,"stringShiftMatches":0,"stringShiftTests":68,"variantRows":3}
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='6814b1d655ec5a0c413a78076e7693b43b3f6de0ca2944135206fcba081c850e'
assert oldCount==20469 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'







s27=json.loads(get(2527));known={(h,i,a,z):k for h,i,j,rr in s27['extractedDelta']for a,z,k,*_ in rr}
assert len(known)==640
previousLinks={(h,i,a,z)for src in (json.loads(get(2568)),p)for h,i,a,z,k,role in src['existingStringLinks']}
assert len(previousLinks)==612
links=[];delta=defaultdict(list);proposal=[];counts=Counter()
for h,c,i,lo,hi,fields,paired,inline,a0,z0 in O['rows']:
    assert (c,lo,hi) in R[h,i]
    assert len(fields)==13 and fields==sorted(fields)
    for a,z,k in fields:
        assert lo<=a<z<=hi and not any(a<v and u<z for u,v in spent[h,i]) and not any(a<v and u<z for u,v,*_ in delta[h,i])
        k='headerVariant.'+k
        delta[h,i].append([a,z,k,2570,'plain']);proposal.append([h,i,a,z,k,'outside',[lo,hi]]);counts[k]+=z-a
    for a,z in [*inline,[a0,z0]]:
        k=known[h,i,a,z]
        assert (h,i,a,z) not in previousLinks
        links.append([h,i,a,z,k,'variantExternalShapedRecord'])
assert len(O['rows'])==7 and len(proposal)==91 and sum(counts.values())==1710
assert len(links)==28 and len({tuple(q[:4])for q in links})==28
assert previousLinks|{tuple(q[:4])for q in links}==set(known)
left=dict(p['offsetNamespaces']);assert left['extracted']==6450903 and left['header2Outside']==45896
left['extracted']-=1710;left['header2Outside']-=1710
ledger=dict(through=2570,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes'],priorOverlaySpanCount=oldCount,
            existingStringLinks=sorted(links))
for k in ('EXP186/atlas.json.xz','EXP1475/third-header-stamp.json.xz','EXP210/header_logs.py','EXP191/manager.py','EXP330/external_document_spans.py'):
    pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
