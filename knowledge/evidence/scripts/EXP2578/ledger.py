"""Audit bounded opaque-copy ranges in the Printing metadata."""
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
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577):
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Printing':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==2806\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='4ebc6ace86411929a113a10731f2a42eb52d8d12119b6a25dd3d78abf79dca5f'
R={}
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='Printing'and a==0 and z==n and(l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==8 and sum(n for c,n in R.values())==2806
assert O['counts']==dict(emptyGroupStrings=38,exactFourthStringCopy=7,footerShape=7,footerShiftMatches=0,footerShiftTests=28,fullOpaqueCopy=5,groupStrings=56,prefixOnlyOpaqueCopy=2,rootClass=8,rootOnly=1,rootShiftMatches=0,rootShiftTests=24,sourceShiftMatches=0,sourceShiftTests=28,streams=8,stringShiftMatches=0,stringShiftTests=256,targetShiftMatches=0,targetShiftTests=28)
assert N['counts']==dict(emptyGroupStrings=17,exactFourthStringCopy=3,footerShape=3,footerShiftMatches=0,footerShiftTests=12,fullOpaqueCopy=2,groupStrings=24,prefixOnlyOpaqueCopy=1,rootClass=20,rootOnly=17,rootShiftMatches=0,rootShiftTests=60,sourceShiftMatches=0,sourceShiftTests=12,streams=20,stringShiftMatches=0,stringShiftTests=176,targetShiftMatches=0,targetShiftTests=12)
assert not O['refused']and not N['refused']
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='8edf32f550f0ae53befc2c563378bd6cf96c028e4ebc06c4e1f9ec07a3bea28a'
assert oldCount==22348 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['printingRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,n,sha,a,b,w,k,fields in O['rows']:
    assert R[h,i]==(c,n) and w==(68 if c<=13000 else 72) and b+w==n and k in(w,w-4)
    assert fields==[[a,a+k,'printing.opaqueBodySourceBytesUnknown'],[a+w,a+w+2,'printing.secondGroupShortWordUnknown'],[b,b+k,'printing.exactOpaqueBodyCopyBytesUnknown']]
    assert sum(hi==a and hi-lo==32 for lo,hi in spent[h,i])==1
    assert (b-32,b)in spent[h,i]
    assert any(lo==a+w+2 for lo,hi in spent[h,i])
    for lo,hi,k0 in fields:
        assert 0<=lo<hi<=n and not any(lo<v and u<hi for u,v in spent[h,i])and not any(lo<v and u<hi for u,v,*_ in delta[h,i])
        delta[h,i].append([lo,hi,k0,2578,'plain']);proposal.append([h,i,lo,hi,k0,'outside',[0,n]]);counts[k0]+=hi-lo
assert len(O['rows'])==7 and len(proposal)==21 and counts==O['mapped'] and sum(counts.values())==998
left=dict(p['offsetNamespaces']);assert left['extracted']==6435964 and left['printingOutside']==1402
left['extracted']-=998;left['printingOutside']-=998
ledger=dict(through=2578,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Printing':1404},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP191/manager.py'):pins[k]=digest((S/k).read_bytes())
pins['EXP2577/original.json.xz']='e3a297347487c405bf538bce16aee03910acb42f1457ba403dd79c46d61f0b02'
pins['EXP2577/net.json.xz']='82cd35da8aab0a247e3a3d36458f8b952f1d4cbe6644f47e38bc88e180e11107'
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
