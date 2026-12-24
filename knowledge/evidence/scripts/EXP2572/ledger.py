"""Audit the checked CusProps literal-list lead and terminal zero spans."""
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
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571):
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
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
R={}
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='CusProps'and a==0 and z==n and(l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==163 and sum(n for c,n in R.values())==102540
assert O['counts']==dict(alreadyMappedTail=82,boundedPrefix=44,checkedListStreams=44,cutListClass=115,cutListZeroTail=112,matchingStreams=163,newTail=30)
assert N['counts']==dict(alreadyMappedTail=17,boundedPrefix=70,checkedListStreams=74,cutListClass=49,cutListZeroTail=48,matchingStreams=350,newTail=31)
assert not any(O['shifted'].values()) and not any(N['shifted'].values())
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='51df3a23d099edf2d9d7462886d0acdb4d03ebc16b0346b41e32c4a57ba9899f'
assert oldCount==21188 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['cusPropsRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,n,hsh,kind,classes,fields in O['rows']:
    assert R[h,i]==(c,n)
    if kind=='terminal':
        assert len(classes)==1 and fields==[[classes[0][1],n,'cusProps.literalCutListZeroTailUnknown']] and n-classes[0][1] in(14,15)
    elif kind=='root':
        assert len(classes)==6
        assert fields==[[classes[3][1],classes[4][0],'cusProps.literalListLeadWordOneUnknown']] and classes[4][0]-classes[3][1]==2
    else:raise ValueError(kind)
    for a,z,k in fields:
        assert 0<=a<z<=n and not any(a<v and u<z for u,v in spent[h,i]) and not any(a<v and u<z for u,v,*_ in delta[h,i])
        delta[h,i].append([a,z,k,2572,'plain']);proposal.append([h,i,a,z,k,'outside',[0,n]]);counts[k]+=z-a
assert len(O['rows'])==74 and len(proposal)==74 and counts=={'cusProps.literalCutListZeroTailUnknown':430,'cusProps.literalListLeadWordOneUnknown':88}
for rr in delta.values():rr.sort()
left=dict(p['offsetNamespaces']);assert left['extracted']==6446681 and left['cusPropsOutside']==22224
left['extracted']-=518;left['cusPropsOutside']-=518
ledger=dict(through=2572,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'Header2':22300},priorOverlaySpanCount=oldCount)
for n,x in zip((2534,2539),O['priorProofSHA256']):pins[f'EXP{n}/original.json.xz']=x
for n,x in zip((2534,2539),N['priorProofSHA256']):pins[f'EXP{n}/net.json.xz']=x
pins['EXP186/atlas.json.xz']=digest((S/'EXP186/atlas.json.xz').read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
