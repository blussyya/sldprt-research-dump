"""Audit new bounded opaque CusProps strings against the complete sparse atlas."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,subprocess,sys

S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    baseProof=base64.b64decode(d["baseProof"])
    negative=[json.loads(lzma.decompress(base64.b64decode(x)))for x in d["negative"]]
    inputWindows=d["windows"]
    N=json.loads(lzma.decompress(base64.b64decode(d['net'])))
    def get(n):return d['prior'][str(n)].encode()
else:
    D=Path(sys.argv[2]).resolve()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    baseProof=(S/'EXP2534/original.json.xz').read_bytes()
    negative=[json.loads(lzma.decompress((D/f'{m}-aliases.json.xz').read_bytes()))for m in ('original','net')]
    inputWindows=json.loads((D/'windows.json').read_bytes())
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(q[4]-q[3]for q in raw)==102540\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
assert digest(baseProof)=='5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8'
bounds={(h,i):(c,n)for h,i,c,a,z,l,r,n,k in rank if k=='CusProps'and a==0 and z==n}
assert len(bounds)==163
R={}
for h,i,c,n,hs,*_ in json.loads(lzma.decompress(baseProof))['rows']:
    assert bounds[h,i]==(c,n)
    R[h,i]=(c,n,hs)
assert len(R)==163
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572,2573,2574,2575,2576,2577,2578,2579,2580,2581,2582,2583,2584,2585,2586,2587,2588,2589,2590,2591,2592,2593,2594,2595,2596,2597,2598,2599):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,k0,*_ in rr:
            check(h,i,a,z)
            if(h,i)in R:typed[h,i][a,z]=k0
assert previous=='bbb6beb2720c0b3c9d3c104b9cfab18896feb7221e428c60941b1bc6ab07b71a'
assert oldCount==27792 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['cusPropsRankSHA256']
allGaps=[];windows=[]
for(h,i),(c,n,hs)in sorted(R.items()):
    cur=0;prev='<start>'
    for a,z in sorted(spent[h,i]):
        assert cur<=a<z<=n and(a,z)in typed[h,i]
        k=typed[h,i][a,z]
        if cur<a:
            allGaps.append([h,i,c,cur,a,prev,k,n,hs])
            if(prev,k)==('cusProps.guardedNameTrailingZeroWordUnknown','cusProps.guardedNameLeadWordUnknownLE32'):
                windows.append(allGaps[-1])
        cur=z;prev=k
    if cur<n:allGaps.append([h,i,c,cur,n,prev,'<end>',n,hs])
assert len(allGaps)==780 and sum(r[4]-r[3]for r in allGaps)==18298
assert len(windows)==57 and sum(r[4]-r[3]for r in windows)==3664 and sorted(windows)==sorted(inputWindows)
assert O['counts']=={'files':9,'prefixFrames':114,'tailPrefixPattern':41,'twoFramePrefix':57,'windows':57}
assert N['counts']=={'files':85,'prefixFrames':3854,'tailPrefixPattern':1798,'twoFramePrefix':1927,'windows':1927}
assert not any(O['shifted'].values())and not any(N['shifted'].values())
assert len(O['rows'])==57 and len(N['rows'])==1927
for Q,expected in zip(negative,({'earlierStringClass':4,'files':21,'intervals':68,'sameListTerminalWitness':67},{'earlierStringClass':5,'files':66,'intervals':212,'sameListTerminalWitness':174})):
    assert Q['counts']==expected and not Q['rows']and not Q['tailRows']
    assert len(Q['refused'])==expected['intervals']
    assert sum(x[-1]=='differentChildAlias'for x in Q['refused'])==expected['earlierStringClass']
    assert all(x[-1]in('differentChildAlias','noAllocatedStringClass')for x in Q['refused'])
fences={(h,i,a,z):(c,n,hs)for h,i,c,a,z,l,r,n,hs in windows}
delta=defaultdict(list);proposal=[];counts=Counter()
for h,i,c,n,hs,a,z,frames,tail in O['rows']:
    assert fences.pop((h,i,a,z))==(c,n,hs)
    assert len(frames)==2 and frames[0][0]==a and frames[0][1]==frames[1][0]and z-frames[1][1]==tail and tail>=12
    for l,r in frames:
        assert a<=l<r<=z and r-l>=4 and(r-l)%2==0
        assert not any(l<v and u<r for u,v in spent[h,i])and not any(l<v and u<r for u,v,*_ in delta[h,i])
        k='cusProps.guardedNameGapOpaqueUnicodeCString'
        delta[h,i].append([l,r,k,2600,'plain']);proposal.append([h,i,l,r,k,'outside',[a,z]]);counts[k]+=r-l
assert not fences and len(proposal)==114 and sum(counts.values())==1380
left=dict(p['offsetNamespaces']);assert left['extracted']==6388232 and left['cusPropsOutside']==18298
left['extracted']-=1380;left['cusPropsOutside']-=1380
previousBytes=p['priorOverlayMappedBytes']|{'CMgr':39636}
ledger=dict(through=2600,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256','legacyHeaderRankSHA256','printingRankSHA256','oleItemDataRankSHA256','modelHeaderRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=previousBytes,priorOverlaySpanCount=oldCount)
assert sum(previousBytes.values())==oldBytes
pins['EXP2534/original.json.xz']=digest(baseProof)
for mode,Q,A in zip(('original','net'),(O,N),negative):
    pins[f'EXP2598/{mode}.json.xz']=Q['priorProofSHA256']
    for n,x in zip((2544,2538,2542),A['priorProofSHA256']):pins[f'EXP{n}/{mode}.json.xz']=x
    if sys.argv[2]!='--stdin':
        for n,x in ((2598,Q['priorProofSHA256']),*zip((2544,2538,2542),A['priorProofSHA256'])):
            assert digest((S/f'EXP{n}/{mode}.json.xz').read_bytes())==x
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
