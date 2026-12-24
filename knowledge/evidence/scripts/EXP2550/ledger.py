"""Check the closed visual-state terminal ranges against the current outside-byte atlas."""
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
    priorProof=base64.b64decode(d['priorProof'])
    prev={}
    for x in d['groups']:prev.update(json.loads(lzma.decompress(base64.b64decode(x))))
    def get(n):
        if n in(2546,2547,2548):return d['ledger'+str(n)].encode()
        if n==2549:
            v=json.loads(lzma.decompress(base64.b64decode(d['ledger2549B64'])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        if n>=2534:
            v=json.loads(lzma.decompress(base64.b64decode(d[str(n)])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        return prev['ledger'+str(n)].encode()
else:
    D=Path(sys.argv[2]).resolve()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    priorProof=(S/'EXP2549/original.json.xz').read_bytes()
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='VisualStates':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==273718\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'original'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='VisualStates';R[h,i].append([c,a,z,l,r,n])
assert len(rank)==5334 and sum(z-a for h,i,c,a,z,l,r,n,k in rank)==273718
assert O['counts']=={"exactSixLiteralClasses":131,"rootFeature":131,"streams":175,"terminal":103,"terminalNewProp":0,"terminalNewState":0,"terminalPropertyReferences":103,"terminalPropertyWrongTypeMatches":0,"terminalRefusals":16,"terminalRootPropertyReferences":0,"terminalRootStateReferences":1,"terminalShiftedPropertyRefMatches":0,"terminalShiftedPropertyRefTests":412,"terminalShiftedStateRefMatches":0,"terminalShiftedStateRefTests":412,"terminalStateReferences":103,"terminalStateWrongTypeMatches":0}
assert N['counts']=={"exactSixLiteralClasses":535,"rootFeature":535,"streams":661,"terminal":270,"terminalNewProp":0,"terminalNewState":0,"terminalPropertyReferences":270,"terminalPropertyWrongTypeMatches":0,"terminalRefusals":245,"terminalRootPropertyReferences":0,"terminalRootStateReferences":10,"terminalShiftedPropertyRefMatches":0,"terminalShiftedPropertyRefTests":1080,"terminalShiftedStateRefMatches":0,"terminalShiftedStateRefTests":1080,"terminalStateReferences":270,"terminalStateWrongTypeMatches":0}
pins={}
oldCount=0;oldBytes=0
spent=defaultdict(list)
def check(h,i,a,z,allowed=False):
    global oldCount,oldBytes
    if allowed:
        assert(h,i)in R
        spent[h,i].append((a,z))
    else:assert (h,i)not in R
    assert a<z
    oldCount+=1;oldBytes+=z-a
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    k=f'EXP{n}/proposal.json';b=(S/k).read_bytes();pins[k]=digest(b)
    for h,i,a,z,*_ in json.loads(b):check(h,i,a,z)
previous=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z,n==2549)
assert previous=='0335e8fc7b32660d4b49da966fdf196b6507a15b640eef95a39d5b3d6903ed73'
assert oldCount==15873 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha=='fd5e550d95dc7633d7bcb3ce309cd82c25fd94512b72efcdeab6ae9a003cdfe1'
assert O['controls']==dict(endMatches=0,endTests=412,slotMatches=0,slotTests=412,startMatches=0,startTests=412)
assert N['controls']==dict(endMatches=0,endTests=1080,slotMatches=0,slotTests=1080,startMatches=0,startTests=1080)
assert digest(priorProof)=='0fd6b7d876c7972020242b471e670a3da221e605da4126e5ea1e860d60f9fc02'
prior=json.loads(lzma.decompress(priorProof))
import gzip
roots={(h,i):(c,header[3],found[1])for h,i,j,c,header,found in json.loads(gzip.decompress((S/'EXP370/ranges.json.gz').read_bytes()))if j is None and found}
props={};states={};countsByStream=Counter()
for h,c,i,lo,hi,sp,pt,st,np,ns in prior['rows']:
    key=(h,i);code,prop,state=roots[key];assert c==code
    pr=props.setdefault(key,{prop});sr=states.setdefault(key,{state});countsByStream[key]+=1
    if np:pr.add(sp[0][0])
    else:assert pt in pr and pt not in sr and pt<lo
    if ns:
        at=sp[3 if np else 1][0];assert at not in pr and at not in sr;sr.add(at)
    else:assert st in sr and st not in pr and st<hi
delta=defaultdict(list);proposal=[];counts=Counter()
for h,c,i,lo,hi,sp,pt,st,np,ns,priorCount in O['rows']:
    key=(h,i);code,prop,state=roots[key];assert c==code and countsByStream[key]==priorCount
    pr=props.setdefault(key,{prop});sr=states.setdefault(key,{state})
    assert not np and not ns and pt in pr and pt not in sr and pt<lo and st in sr and st not in pr and st<lo+2
    cells=[rr for rr in R[key]if rr[0]==c and rr[1]==lo and rr[2]==hi]
    assert len(cells)==1 and cells[0][3:5]==['visualComponent.terminalWords','<end>'] and cells[0][5]==hi
    assert hi-lo==12 and sp==[[lo,lo+2,'propertyAttributeObjectReference'],[lo+2,lo+4,'stateAttributeObjectReference'],[lo+4,hi,'terminalZeroWordsUnknown']]
    labels=('visualComponent.propertyAttributeObjectReferenceLE16','visualComponent.stateAttributeObjectReferenceLE16','visualComponent.terminalZeroWordsUnknown')
    for (a,z,_),k in zip(sp,labels):
        assert not any(a<v and u<z for u,v in spent[key])
        assert not any(a<v and u<z for u,v,*_ in delta[key])
        delta[key].append([a,z,k,2550,'plain']);proposal.append([h,i,a,z,k,'outside',[lo,hi],pt,st]);counts[k]+=z-a
assert len(O['rows'])==103 and len(proposal)==309 and counts=={'visualComponent.propertyAttributeObjectReferenceLE16':206,'visualComponent.stateAttributeObjectReferenceLE16':206,'visualComponent.terminalZeroWordsUnknown':824}
left=dict(p['offsetNamespaces']);assert left['extracted']==6477525 and left['visualStatesOutside']==267332
left['extracted']-=1236;left['visualStatesOutside']-=1236
ledger=dict(through=2550,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'VisualStates':6386},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP370/ranges.json.gz','EXP374/ranges.json.gz','EXP546/original-ranges.json.xz','EXP1283/check_expanded_visual.py'):
    pins[k]=digest((S/k).read_bytes())
pins['EXP2549/original.json.xz']=digest(priorProof)
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
