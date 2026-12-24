"""Check replayed visual-state attribute ranges against the current outside-byte atlas."""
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
        if n>=2534:
            v=json.loads(lzma.decompress(base64.b64decode(d[str(n)])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        return prev['ledger'+str(n)].encode()
else:
    D=Path(sys.argv[2]).resolve()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='VisualStates':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==273718\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'original'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='VisualStates';R[h,i].append([c,a,z,l,r,n])
assert len(rank)==5334 and sum(z-a for h,i,c,a,z,l,r,n,k in rank)==273718
assert O['counts']=={"bodyFrames":975,"exactAdjacent":849,"exactSixLiteralClasses":131,"newProp":115,"newState":115,"propertyReferences":734,"propertyWrongTypeMatches":0,"rootFeature":131,"rootPropertyReferences":7,"rootStateReferences":501,"shiftedPropertyRefMatches":0,"shiftedPropertyRefTests":2936,"shiftedStateRefMatches":0,"shiftedStateRefTests":2936,"stateReferences":734,"stateWrongTypeMatches":0,"streams":175,"streamsWithAdjacent":116}
assert N['counts']=={"bodyFrames":6046,"exactAdjacent":5518,"exactSixLiteralClasses":535,"newProp":517,"newState":504,"propertyReferences":5001,"propertyWrongTypeMatches":0,"rootFeature":535,"rootPropertyReferences":0,"rootStateReferences":2086,"shiftedPropertyRefMatches":0,"shiftedPropertyRefTests":20004,"shiftedStateRefMatches":0,"shiftedStateRefTests":20056,"stateReferences":5014,"stateWrongTypeMatches":0,"streams":661,"streamsWithAdjacent":517}
pins={}
oldCount=0;oldBytes=0
def check(h,i,a,z):
    global oldCount,oldBytes
    assert (h,i)not in R
    assert a<z
    oldCount+=1;oldBytes+=z-a
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    k=f'EXP{n}/proposal.json';b=(S/k).read_bytes();pins[k]=digest(b)
    for h,i,a,z,*_ in json.loads(b):check(h,i,a,z)
previous=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='b279eaf263ac512b2d910719b0c31c34ea06297c86a48bb2b04700b9ad77be98'
assert oldCount==13715 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha=='fd5e550d95dc7633d7bcb3ce309cd82c25fd94512b72efcdeab6ae9a003cdfe1'
assert O['controls']==dict(slotMatches=0,slotTests=464,startMatches=0,startTests=464)
assert N['controls']==dict(slotMatches=0,slotTests=2068,startMatches=0,startTests=2068)
import gzip
roots={(h,i):(c,header[3],found[1])for h,i,j,c,header,found in json.loads(gzip.decompress((S/'EXP370/ranges.json.gz').read_bytes()))if j is None and found}
delta=defaultdict(list);proposal=[];counts=Counter();props={};states={}
labels={name:'visualComponent.'+name+suffix for name,suffix in (
 ('shortPropertyAttributeClass','LE16'),('propertyAttributeCount','LE32'),('nullPropertyReference','LE16'),('propertyAttributeObjectReference','LE16'),
 ('shortStateAttributeClass','LE16'),('stateAttributeCount','LE32'),('stateAttributeWordsUnknown',''),('stateAttributeObjectReference','LE16'))}
for h,c,i,lo,hi,sp,pt,st,np,ns in O['rows']:
    key=(h,i);code,prop,state=roots[key];assert c==code
    pr=props.setdefault(key,{prop});sr=states.setdefault(key,{state})
    cells=[rr for rr in R[key]if rr[0]==c and rr[1]==lo and rr[2]==hi]
    assert len(cells)==1 and cells[0][3:5]==['visualComponent.terminalWords','visualComponent.componentClassTag']
    assert sp[0][0]==lo and sp[-1][1]==hi and all(x[1]==y[0]for x,y in zip(sp,sp[1:]))
    pos=lo
    if np:
        assert pt is None and sp[:3]==[[pos,pos+2,'shortPropertyAttributeClass'],[pos+2,pos+6,'propertyAttributeCount'],[pos+6,pos+8,'nullPropertyReference']]
        assert pos not in pr and pos not in sr
        pr.add(pos);pos+=8;sp0=3
    else:
        assert pt in pr and pt not in sr and pt<pos and sp[0]==[pos,pos+2,'propertyAttributeObjectReference']
        pos+=2;sp0=1
    if ns:
        assert st is None and sp[sp0:]==[[pos,pos+2,'shortStateAttributeClass'],[pos+2,pos+6,'stateAttributeCount'],[pos+6,pos+22,'stateAttributeWordsUnknown']]
        assert pos not in pr and pos not in sr
        sr.add(pos)
    else:assert st in sr and st not in pr and st<pos and sp[sp0:]==[[pos,pos+2,'stateAttributeObjectReference']]
    for a,z,k in sp:
        assert lo<=a<z<=hi and not any(a<v and u<z for u,v,*_ in delta[key])
        k=labels[k];delta[key].append([a,z,k,2549,'plain']);proposal.append([h,i,a,z,k,'outside',[lo,hi],pt,st]);counts[k]+=z-a
assert len(O['rows'])==849 and sum(counts.values())==6386
assert counts==dict([('visualComponent.shortPropertyAttributeClassLE16',230),('visualComponent.propertyAttributeCountLE32',460),('visualComponent.nullPropertyReferenceLE16',230),('visualComponent.propertyAttributeObjectReferenceLE16',1468),('visualComponent.shortStateAttributeClassLE16',230),('visualComponent.stateAttributeCountLE32',460),('visualComponent.stateAttributeWordsUnknown',1840),('visualComponent.stateAttributeObjectReferenceLE16',1468)])
left=dict(p['offsetNamespaces']);assert left['extracted']==6483911
left['extracted']-=6386;left['visualStatesOutside']=273718-6386
ledger=dict(through=2549,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256')},
            visualStatesRankSHA256=rankSha,priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CnfgObjs':4611},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP370/ranges.json.gz','EXP374/ranges.json.gz','EXP546/original-ranges.json.xz','EXP1283/check_expanded_visual.py'):
    pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
