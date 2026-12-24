"""Check bounded CObject lead bytes against the current outside-byte atlas."""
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
        if n in(2546,2547):return d['ledger'+str(n)].encode()
        if n>=2534:
            v=json.loads(lzma.decompress(base64.b64decode(d[str(n)])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        return prev['ledger'+str(n)].encode()
else:
    D=Path(sys.argv[2]).resolve()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CnfgObjs':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==23381\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'original'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='CnfgObjs';R[h,i].append([c,a,z,l,r,n])
assert len(rank)==3053 and sum(z-a for h,i,c,a,z,l,r,n,k in rank)==23381
assert O['counts']==dict(earlierObjectSlot=84,equalsFollowingPacketCount=0,equalsInitialParameterCount=58,equalsInitialParameterCountPlusOne=29,exactPriorParameterEnd=87,groups=87,literalClassIndex=3,modeMatchesPartClass=29,oneMode=29,sameScopeEarlierSlot=3,shiftTests=348,shifted=0,streams=4,variantCountRelation=87,zeroMode=58)
assert N['counts']==dict(oneLead=0,packetShape=0,priorParameterBoundary=0,rightLiteralHelper=1,shiftTests=4,shifted=0,standardEmptyOwnerFooter=0,streams=990,strings=1,zeroLead=1)
pins={}
oldCount=0;oldBytes=0
spent=defaultdict(list)
def check(h,i,a,z,allowed=False):
    global oldCount,oldBytes
    if allowed:
        assert (h,i) in R and z-a==18
        spent[h,i].append((a,z))
    else:assert (h,i)not in R
    assert a<z
    oldCount+=1;oldBytes+=z-a
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    k=f'EXP{n}/proposal.json';b=(S/k).read_bytes();pins[k]=digest(b)
    for h,i,a,z,*_ in json.loads(b):check(h,i,a,z)
previous=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z,n==2547)
assert previous=='b014276492378ca4bde6ef91bccd95d5668cbb869b1dfb92a787e372cbf52022'
assert oldCount==13541 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
priorRows=json.loads((S/'EXP1494/cnfg-cobject-variants.json').read_bytes())['rows']
witness={(h,i,a,z):bool(packets)for h,i,c,a,z,first,end,packets in priorRows}
assert len(witness)==87
parameters={v['file']:{x['stop']:(x['at'],x['nameAt'])for x in v['parameters']}for v in json.loads(lzma.decompress((S/'EXP1022/checked.json.xz').read_bytes()))['rows']}
delta=defaultdict(list);proposal=[];counts=Counter()
for h,c,i,lo,hi,parameterAt,nameAt,mode,eq0,eq1,eqCount,earlier,sameScope,nonempty in O['rows']:
    assert witness.pop((h,i,lo,hi))==nonempty
    assert parameters[h][lo]==(parameterAt,nameAt)
    assert not eqCount and eq0==(not mode)and eq1==mode
    assert spent[h,i].count((lo+36,lo+54))==1
    cells=[rr for rr in R[h,i]if rr[0]==c and rr[1]==lo and rr[2]==lo+56]
    assert len(cells)==1;_,_,_,l,r,n=cells[0]
    assert l=='cnfgObjs.parameterTailUnknown'
    if nonempty:assert r=='cnfgCObjectRef.earlierObjectSlotLE16'
    else:assert r in ('cnfgObjs.referenceClass','configPropertyHelper.class')
    for a,z in ((lo,lo+24),(lo+25,lo+36)):
        assert not any(a<v and u<z for u,v in spent[h,i])
        assert not any(a<v and u<z for u,v,*_ in delta[h,i])
        k='cnfgCObjectRef.boundedLeadZeroBytesUnknownRole'
        delta[h,i].append([a,z,k,2548,'plain']);proposal.append([h,i,a,z,k,'outside',[lo,lo+56]]);counts[k]+=z-a
assert not witness and len(proposal)==174 and counts=={'cnfgCObjectRef.boundedLeadZeroBytesUnknownRole':3045}
left=dict(p['offsetNamespaces']);assert left['extracted']==6486956 and left['cnfgObjsOutside']==21815
left['extracted']-=3045;left['cnfgObjsOutside']-=3045
ledger=dict(through=2548,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CnfgObjs':1566},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP1489/cnfg-cobject.json','EXP1494/cnfg-cobject-variants.json','EXP1020/checked-own.json.xz','EXP1022/checked.json.xz','EXP1028/checked.json.xz'):
    pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
