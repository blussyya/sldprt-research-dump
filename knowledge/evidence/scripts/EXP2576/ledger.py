"""Audit bound legacy Header external-class and string spans."""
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
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575):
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==3963\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='18ab6a49aec91591e1c2a7631d027d4fa9801e9a10707e2113ddf48ba51ff62c'
R={}
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='Header' and a==0 and z==n and (l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==3 and sum(n for c,n in R.values())==3963
assert O['counts']==dict(checkedTwoStrings=2,classShiftMatches=0,classShiftTests=20,externalClassPair=2,legacyStreams=3,literalListForm=1,pinnedLogEnd=3,stringShiftMatches=0,stringShiftTests=16)
assert len(O['refused'])==1 and O['refused'][0][-1]=='externalClassPair'
assert not N['counts']and not N['rows']and not N['refused']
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='2fa8e4f77e5343ec274cfaf968f2c33443f59fe1a3ec19b6c43bdfe063b27fbb'
assert oldCount==22258 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['legacyHeaderRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,c,i,n,sha,end,fields in O['rows']:
    assert R[h,i]==(c,n)
    assert end=={629:1317,1950:1636}[c]
    old=sorted(spent[h,i]);assert old[0][0]==0 and old[-1][1]==end and all(x[1]==y[0]for x,y in zip(old,old[1:]))
    assert fields[0][0]==end+(8 if c==629 else 14)
    assert len(fields)==(6 if c==629 else 5)
    assert fields[-3][2]==fields[-2][2]=='legacyHeader.externalOpaqueUnicodeCString'
    assert fields[-2][0]-fields[-3][1]==4 and fields[-1]==[fields[-2][1],fields[-2][1]+4,'legacyHeader.externalPostStringZeroWordUnknown']
    for a,z,k in fields:
        assert end<=a<z<=n and not any(a<v and u<z for u,v in old)and not any(a<v and u<z for u,v,*_ in delta[h,i])
        delta[h,i].append([a,z,k,2576,'plain']);proposal.append([h,i,a,z,k,'outside',[end,n]]);counts[k]+=z-a
assert len(O['rows'])==2 and len(proposal)==11 and counts==O['mapped'] and sum(counts.values())==319
left=dict(p['offsetNamespaces']);assert left['extracted']==6437687 and left['legacyHeaderOutside']==565
left['extracted']-=319;left['legacyHeaderOutside']-=319
ledger=dict(through=2576,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Header':3398},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP210/header_logs.py','EXP191/manager.py'):pins[k]=digest((S/k).read_bytes())
pins['EXP2575/original.json.xz']='694de2a34cc18354c42ed5cfe74b08547772f77b774d412db7dadb8e8c4ecaf6'
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
