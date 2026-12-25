"""Audit remaining literal CMgr document-metadata ranges against all sparse layers."""
import json,sys,subprocess,lzma,base64,collections
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    data=json.load(sys.stdin)
    def get(n):return data['prior'][str(n)].encode()
    winRaw=base64.b64decode(data['windows'])
    proofs=[base64.b64decode(data[k])for k in ('original','net','short')]
else:
    D=Path(sys.argv[2]).resolve()
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
    winRaw=(D/'windows.json.xz').read_bytes()
    proofs=[(D/'original.json.xz').read_bytes(),b''.join((D/f'net.part{j:02}.xz').read_bytes()for j in range(2)),(D/'original-short.json.xz').read_bytes()]
assert digest(winRaw)=='1a0e41d796dccc0fa2de15f35183d5d1f4c91af3aaf6944c63a606bcffbefc64'
assert tuple(map(digest,proofs))==('bbd2c3d8c9c13d818598d2e9f02ee0ada7418c9b9e1f22212e20da366ca98345','8c642b5111b150fb54e9b67b9073ae7cf6259851e4a7a17a7f329f986bb0bbc4','b285b72eee3e549eb91621acd5c421fc9e68fbd1787fd8ffc67d3fcbaf4dc34e')
O,N,T=[json.loads(lzma.decompress(b))for b in proofs]
windows=json.loads(lzma.decompress(winRaw))
pins={}
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CMgr':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==506051\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
assert rankSha=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'

R=collections.defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:R[h,i].append((c,a,z,l,r,n))
spent=collections.defaultdict(list);oldCount=0;oldBytes=0
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    f=f'EXP{n}/proposal.json';b=(S/f).read_bytes();pins[f]=digest(b)
    for h,i,a,z,k,*_ in json.loads(b):
        oldCount+=1;oldBytes+=z-a
        if(h,i)in R:spent[h,i].append([a,z,k])
prev=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2606)):
    f=f'EXP{n}/ledger.json';raw=(S/f).read_bytes()if n<=2431 else get(n);pins[f]=digest(raw)
    d=json.loads(raw)
    assert d['through']==n and(prev is None or d['priorLedgerSHA256']==prev)
    prev=digest(raw)
    for h,i,j,rows in d['extractedDelta']:
        assert j is None
        for a,z,k,*_ in rows:
            oldCount+=1;oldBytes+=z-a
            if(h,i)in R:spent[h,i].append([a,z,k])
assert prev=='fa99e18e591780d87c597667deb85b22ae8a9aeb661163ba8dd74b1ff00cf09d'
remaining=[]
for(h,i),rr in R.items():
    known=sorted(spent[h,i])
    for c,a,z,l,r,n in rr:
        cur=a;left=l
        for x,y,k in known:
            if y<=a or x>=z:continue
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k,n])
            cur=y;left=k
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
assert sum(r[4]-r[3]for r in remaining)==466415
base=S/'EXP2181/delta-and-ledger.json';pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
assert all((h,i)not in R for h,i,j,rr in json.loads(base.read_bytes())['delta'])
assert oldCount==27906 and sum(d['priorOverlayMappedBytes'].values())==oldBytes
safe={'managerObjects.configurationString','managerObjects.documentClass','configuration.namedNode','clockTail.firstEmptyCString','clockTail.secondEmptyCString','cmgrHeaderCopy.configurationStamp','cmgrClockGraph.firstEmptyCString','cmgrClockGraph.secondEmptyCString','cmgrPrecompact.savedReleaseLowLE16','cmgrBuild.yearAndDay','shortPropertyTable.ownerLabel','managerPropertyList.configurationOwnerLabelCString','managerPropertyList.documentOwnerLabelCString','managerCreationList.creationListClass','managerCreationList.filetimeHighThenLow','cmgrExternalCopy.referencedConfigurationCString','cmgrExternalCopy.externalPathCString','cmgrExternalCopy.headerPairedPathCString','cmgrExternalCopy.headerPairedBasenameCString'}
selected=sorted(x for x in remaining if x[5]in safe and x[6]in safe)
assert selected==sorted(windows)and len(selected)==521 and sum(x[4]-x[3]for x in selected)==154327 and len({x[0]for x in selected})==180
assert O['counts']==dict(files=180,windows=521,literalPairs=12,classShiftTests=48,boundedWidePair=12,firstNonempty=0,secondNonempty=12,bothNonempty=0,bothEmpty=0,partBasenamePair=0,stringShiftTests=96)
assert N['counts']==dict(files=1000,windows=1000,literalPairs=980,classShiftTests=3920,boundedWidePair=971,firstNonempty=876,secondNonempty=971,bothNonempty=876,bothEmpty=0,partBasenamePair=875,stringShiftTests=7768)
assert not any(O['shifted'].values())and not any(N['shifted'].values())
assert len(O['rows'])==12 and not O['refused']and len(N['rows'])==971 and len(N['refused'])==9 and all(r[-1]=='shape'for r in N['refused'])
assert T['counts']==dict(boundedCandidates=99,candidatesWithPairedHeaderSource=29,files=180,filesWithPairedHeaderSource=33,literalSources=118,otherNamedScopePair=0,pairedHeaderSources=52)
assert not T['rows']and not T['headerPairs']and not T['otherScope']
bound={(h,i,a,z,l,r):(c,n)for h,i,c,a,z,l,r,n in selected}
delta=collections.defaultdict(list);proposal=[];counts=collections.Counter()
for h,i,c,n,hs,a,stop,(lo,hi,l,r),fields in O['rows']:
    assert bound[h,i,lo,hi,l,r]==(c,n) and lo<=a<stop<=hi and len(fields)==4
    assert fields[0][0]==a and fields[0][1]==fields[1][0] and fields[1][1]==fields[2][0]
    assert fields[0][1]-a==19 and fields[1][1]-fields[1][0]==23 and fields[2][1]-fields[2][0]==4
    for x,y,k in fields:
        assert a<=x<y<=stop and not any(x<v and u<y for u,v,*_ in spent[h,i])and not any(x<v and u<y for u,v,*_ in delta[h,i])
        delta[h,i].append([x,y,k,2606,'plain']);proposal.append([h,i,x,y,k,'outside',[lo,hi,l,r]]);counts[k]+=y-x
assert len(proposal)==48 and sum(counts.values())==742
left=dict(d['offsetNamespaces']);assert left['extracted']==6386852 and left['cmgrOutside']==466415
left['extracted']-=742;left['cmgrOutside']-=742
ledger=dict(d,through=2606,offsetNamespaces=left,extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],priorLedgerSHA256=prev,counts=dict(counts),priorOverlaySpanCount=oldCount)
for n,hs in zip((2567,2570,2581,2585,2586),T['priorProofSHA256']):
    k=f'EXP{n}/original.json.xz'
    if sys.argv[2]!='--stdin':assert digest((S/k).read_bytes())==hs
    pins[k]=hs
for k in ('EXP186/atlas.json.xz','EXP191/manager.py','EXP330/external_document_spans.py'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
