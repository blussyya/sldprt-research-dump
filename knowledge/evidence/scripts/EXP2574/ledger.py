"""Audit the fixed zero bands before bounded CMgr terminal strings."""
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
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573):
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'original'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
R={}
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='CMgr'
    if l=='managerCreationList.filetimeHighThenLow'and r=='<end>':
        assert(h,i)not in R and z==n
        R[h,i]=(c,a,z)
assert len(R)==148 and sum(z-a for c,a,z in R.values())==9080
assert O['counts']==dict(accepted=88,fullMiddleZeroBand=84,middleBandRefused=4,shiftMatches=0,shiftTests=352,streams=148,terminalGaps=148,widthCandidates=88,zeroBandUnknownBytes=4634)
assert N['counts']==dict(accepted=1,fullMiddleZeroBand=1,shiftMatches=0,shiftTests=4,streams=1000,terminalGaps=529,widthCandidates=1,zeroBandUnknownBytes=54)
assert not O['refused'] and not N['refused']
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='69801be3cecae31b6d8effccf2e851a38042ea4dae88ccf117ef9ead8b378b34'
assert oldCount==21382 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['cmgrRankSHA256']=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'
OR={(h,i):sp[-1][1]for h,i,sp in json.loads(lzma.decompress((S/'EXP584/original-ranges.json.xz').read_bytes()))}
LAYOUT={15000:{76:56,78:58},16000:{78:58},17000:{82:58},18000:{86:58},19000:{90:58}}
delta=defaultdict(list);proposal=[];counts=Counter()
for h,c,i,lo,hi,fields in O['rows']:
    assert R[h,i]==(c,lo,hi) and OR[h[:8],i]==lo
    at=lo+LAYOUT[c][hi-lo]
    assert (at,at+4)in spent[h,i] and (at+4,at+16)in spent[h,i] and (at+16,at+20)in spent[h,i]
    expect=[[lo,lo+8,'zeroBandUnknown'],[lo+9,lo+20,'zeroBandUnknown']]
    if len(fields)==4:expect.append([lo+22,lo+50,'zeroBandUnknown'])
    expect.append([lo+51,at,'zeroBandUnknown'])
    assert fields==expect
    for a,z,k in fields:
        assert lo<=a<z<=at and not any(a<v and u<z for u,v in spent[h,i]) and not any(a<v and u<z for u,v,*_ in delta[h,i])
        k='cmgrCreationTail.'+k
        delta[h,i].append([a,z,k,2574,'plain']);proposal.append([h,i,a,z,k,'outside',[lo,hi]]);counts[k]+=z-a
assert len(O['rows'])==88 and len(proposal)==348 and counts=={'cmgrCreationTail.zeroBandUnknown':4634}
left=dict(p['offsetNamespaces']);assert left['extracted']==6445719 and left['cmgrOutside']==481145
left['extracted']-=4634;left['cmgrOutside']-=4634
ledger=dict(through=2574,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'ThirdPtySTGStore':578},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP584/original-ranges.json.xz','EXP191/manager.py'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
