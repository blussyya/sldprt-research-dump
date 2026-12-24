"""Audit fixed ModelHeader metadata zero bands between pinned offset fences."""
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
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582):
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Config-N-ModelHeader':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==53261\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='acc5a6a22cebefc56e2c42179611adc2f9e484ece1e4901ebed4b34cd1d242e3'
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='Config-N-ModelHeader'
    if(l,r)in(('headerStamp.prePairModelStampsWord0CopyLE32','headerStamp.modelStampsWord8CopyLE32'),('headerStamp.modelStampsWord8CopyLE32','headerStamp.modelStampsWord0CopyLE32')):
        R[h,i].append((c,a,z,n))
assert len(R)==152 and sum(map(len,R.values()))==301
assert O['counts']==dict(accepted=149,checked=149,pairGapZero=149,shiftTests=596,suffix12=108,suffix16=41,width17=30,width18=119)
assert N['counts']==dict(accepted=337,checked=337,pairGapRefused=1,pairGapZero=336,shiftTests=1348,suffix12=333,suffix16=4,width17=295,width18=42)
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='216d384262416cb8e827e76d46869aa733a11baccfe6ff024571b443ab4d5a0f'
assert oldCount==23669 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['modelHeaderRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,cfg,n,start,end,g,j,q,fields in O['rows']:
    r=R[h,i]
    assert r==[(c,start,end,n),(c,end+4,end+12,n)]
    assert j-g in(17,18)and end-q in(12,16)
    assert (j,q)in spent[h,i]
    expected=[[g,g+1,'modelHeader.stampGapZeroBandUnknown'],[j-11,j-4,'modelHeader.stampGapZeroBandUnknown'],[q+4,q+8,'modelHeader.stampGapZeroBandUnknown']]
    if end-q==16:expected.append([q+12,end,'modelHeader.stampGapZeroBandUnknown'])
    expected.append([end+4,end+12,'modelHeader.stampPairZeroBandUnknown'])
    assert fields==expected
    for u,v,k in fields:
        scope=[(l,z)for _,l,z,_ in r if l<=u<v<=z]
        assert len(scope)==1 and not any(u<z and l<v for l,z in spent[h,i])and not any(u<z and l<v for l,z,*_ in delta[h,i])
        delta[h,i].append([u,v,k,2583,'plain']);proposal.append([h,i,u,v,k,'outside',list(scope[0])]);counts[k]+=v-u
assert len(O['rows'])==149 and len(proposal)==637 and counts==O['mapped'] and sum(counts.values())==3144
left=dict(p['offsetNamespaces']);assert left['extracted']==6422813 and left['modelHeaderOutside']==41604
left['extracted']-=3144;left['modelHeaderOutside']-=3144
ledger=dict(through=2583,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Config-N-ModelHeader':11657},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP1475/third-header-stamp.json.xz','EXP191/manager.py'):pins[k]=digest((S/k).read_bytes())
pins.update({'EXP2582/original.json.xz':'8fafaf49654e6456d9b1f9b0113b25807359182fc04ab775c75b42abe466b33c','EXP2582/net.json.xz':'ff4805f38e13164547720354f20e8698c4d4280ab870fdabf8cb31344575d43a'})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
