"""Audit six zero bands before the checked Definition journal CString triple."""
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Definition':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==97031\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'
R={(h,i):(c,a,z,n)for h,i,c,a,z,l,r,n,k in rank if(l,r)==('definition.journalName','<end>')}
assert len(R)==209 and all(z==n for c,a,z,n in R.values())
assert O['counts']=={"additionalWidth139":0,"historyBuildDayMatches":0,"historyReleaseMatches":0,"historySecondMatches":0,"historyWordTests":8610,"journal":209,"refused":4,"rows":205,"shiftMatches":0,"shiftTests":820}
assert N['counts']=={"additionalWidth139":119,"historyBuildDayMatches":0,"historyReleaseMatches":0,"historySecondMatches":0,"historyWordTests":39438,"journal":1000,"refused":61,"rows":939,"shiftMatches":0,"shiftTests":3756}
assert O['byWidth']=={"127":27,"165":3,"181":4,"189":4,"193":29,"199":17,"215":62,"219":45,"223":14}
assert N['byWidth']=={"127":24,"139":119,"165":54,"181":111,"189":182,"193":322,"199":102,"215":13,"219":12}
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586,2587,2588,2589,2590,2591,2592,2593,2594):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,k0,*_ in rr:
            check(h,i,a,z)
            if(h,i)in R:typed[h,i][a,z]=k0
assert previous=='7cea968091acc9068954af6b6ea478136dc99d49a5f48fba9c95043a22bffec7'
assert oldCount==26116 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['definitionRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,c,i,a,z,hs,fields in O['rows']:
    assert R[h,i]==(c,a,z,z) and len(fields)==6
    assert typed[h,i][a+45,a+47]=='definitionJournalTail.boundedZeroBridgeUnknown'
    assert typed[h,i][a+47,a+51]=='definitionJournalTail.emptyCString'
    assert fields==[[a+l,a+r,'definitionJournalTail.prefixZeroBandUnknown']for l,r in((4,10),(11,16),(17,24),(25,29),(30,36),(39,45))]
    for l,r,k in fields:
        assert not any(l<v and u<r for u,v in spent[h,i])and not any(l<v and u<r for u,v,*_ in delta[h,i])
        delta[h,i].append([l,r,k,2595,'plain']);proposal.append([h,i,l,r,k,'outside',[a,a+45]]);counts[k]+=r-l
assert len(O['rows'])==205 and len(proposal)==1230 and sum(counts.values())==6970
left=dict(p['offsetNamespaces']);assert left['extracted']==6400726 and left['definitionOutside']==84375
left['extracted']-=6970;left['definitionOutside']-=6970
ledger=dict(through=2595,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Config-N-ModelHeader':20345},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP191/manager.py'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
