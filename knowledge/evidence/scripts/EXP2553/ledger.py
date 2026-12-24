"""Check resumed visual-state metadata references after inline property objects."""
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
    headerProof=base64.b64decode(d['headerProof'])
    prev={}
    for x in d['groups']:prev.update(json.loads(lzma.decompress(base64.b64decode(x))))
    def get(n):
        if n in(2546,2547,2548):return d['ledger'+str(n)].encode()
        if n in(2549,2550,2551,2552):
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
    priorProof=(S/'EXP2549/original.json.xz').read_bytes()
    headerProof=(S/'EXP2552/original.json.xz').read_bytes()
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='VisualStates':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==273718\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'original'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
R=defaultdict(list)
for h,i,c,a,z,l,r,n,k in rank:
    assert k=='VisualStates';R[h,i].append([c,a,z,l,r,n])
assert len(rank)==5334 and sum(z-a for h,i,c,a,z,l,r,n,k in rank)==273718
assert O['counts']=={"inlineHeaders":9,"inlinePropertyReferences":21,"inlineRootTailCopies":2,"inlineShiftMatches":0,"inlineShiftTests":36,"inlineStateShiftMatches":0,"inlineStateShiftTests":36,"inlineStreams":7,"newGaps":81,"newPropertyCount":7,"newStateCount":7,"shiftedPropertyRefMatches":0,"shiftedPropertyRefTests":296,"shiftedStateRefMatches":0,"shiftedStateRefTests":296,"streams":175,"streamsWithInlineReference":2}
assert N['counts']=={"inlineHeaders":18,"inlinePropertyReferences":23,"inlineRootTailCopies":16,"inlineShiftMatches":0,"inlineShiftTests":72,"inlineStateShiftMatches":0,"inlineStateShiftTests":72,"inlineStreams":13,"newGaps":136,"newPropertyCount":6,"newStateCount":10,"shiftedPropertyRefMatches":0,"shiftedPropertyRefTests":520,"shiftedStateRefMatches":0,"shiftedStateRefTests":504,"streams":661,"streamsWithInlineReference":4}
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
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z,n in(2549,2550,2551,2552))
assert previous=='fd8f09eb2d73ad626dc523915972f6957260067c2961865024171fa0dd83cb31'
assert oldCount==16217 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha=='fd5e550d95dc7633d7bcb3ce309cd82c25fd94512b72efcdeab6ae9a003cdfe1'
assert digest(priorProof)=='0fd6b7d876c7972020242b471e670a3da221e605da4126e5ea1e860d60f9fc02'
assert digest(headerProof)=='4cf425952afeec8d4604696327c35dff6da3ca9891f8d0bc68eca9b3137ed921'
prior=json.loads(lzma.decompress(priorProof))
headers={(h,i,a,z)for h,c,i,a,z,*_ in json.loads(lzma.decompress(headerProof))['rows']}
import gzip
roots={(h,i):(c,head[3],found[1])for h,i,j,c,head,found in json.loads(gzip.decompress((S/'EXP370/ranges.json.gz').read_bytes()))if j is None and found}
app={(h,i,start):offs[-1]for h,i,c,start,p0,first,second,t,offs,*_ in json.loads(gzip.decompress((S/'EXP327/ranges.json.gz').read_bytes()))}
fences={(h,i,a)for h,i,j,k,c,sp in json.loads(gzip.decompress((S/'EXP614/ranges.json.gz').read_bytes()))if j is None for a,z,k in sp if k=='faceDeclaration'}
keys={(h,i)for h,c,i,*_ in O['inlineRows']}
events=defaultdict(list)
for h,c,i,lo,hi,sp,pt,st,np,ns in prior['rows']:
    if (h,i)in keys:events[h,i].append([lo,'prior',c,hi,sp,pt,st,np,ns])
for h,c,i,lo,raw,e,st,q,target,same,slot in O['inlineRows']:
    events[h,i].append([lo,'inline',c,raw,e,st,q,target,same,slot])
for h,c,i,lo,hi,sp,pt,st,np,ns,kind in O['rows']:
    events[h,i].append([lo,kind,c,hi,sp,pt,st,np,ns])
delta=defaultdict(list);proposal=[];counts=Counter();links=Counter()
labels={name:'visualComponent.'+name+suffix for name,suffix in (
 ('shortPropertyAttributeClass','LE16'),('propertyAttributeCount','LE32'),('nullPropertyReference','LE16'),('propertyAttributeObjectReference','LE16'),('shortVisualPropertyClass','LE16'),
 ('shortStateAttributeClass','LE16'),('stateAttributeCount','LE32'),('stateAttributeWordsUnknown',''),('stateAttributeObjectReference','LE16'),('terminalZeroWordsUnknown',''))}
def add(key,lo,hi,sp):
    h,i=key
    for a,z,k in sp:
        assert lo<=a<z<=hi and not any(a<v and u<z for u,v in spent[key])and not any(a<v and u<z for u,v,*_ in delta[key])
        k=labels[k];delta[key].append([a,z,k,2553,'plain']);proposal.append([h,i,a,z,k,'outside',[lo,hi]]);counts[k]+=z-a
def bound(key,c,lo,hi,allowed):
    cells=[r for r in R[key]if r[0]==c and r[1]==lo and r[2]==hi]
    assert len(cells)==1 and tuple(cells[0][3:5])in allowed
for key,rr in sorted(events.items()):
    h,i=key;c,prop,state=roots[key];pr={prop};sr={state};inlineSources=set();last=13
    for event in sorted(rr):
        lo,kind,code,*v=event;assert c==code
        if kind=='inline':
            raw,e,st,q,target,same,slot=v
            assert raw-lo==8 and app[h,i,raw]==e and target in sr and target not in pr and target<st and q-st==2 and slot==last+3
            bound(key,c,lo,raw,{('visualComponent.terminalWords','copiedAppearance.initialRGB')})
            hd=[[lo,lo+2,'shortPropertyAttributeClass'],[lo+2,lo+6,'propertyAttributeCount'],[lo+6,raw,'shortVisualPropertyClass']]
            if(h,i,lo,raw)in headers:
                headers.remove((h,i,lo,raw));assert all((a,z)in spent[key]for a,z,k in hd)
            else:
                add(key,lo,raw,hd);links['newInlineHeader']+=1
            bound(key,c,st,q,{('appearanceTail.fieldsUnknown','visualComponent.componentClassTag'),('appearanceTail.CString','visualComponent.componentClassTag')})
            add(key,st,q,[[st,q,'stateAttributeObjectReference']]);links['inlineStateReference']+=1
            assert lo not in pr and lo not in sr;pr.add(lo);inlineSources.add(lo);last+=4
            continue
        hi,sp,pt,st,np,ns=v;pos=lo
        if np:
            assert pt is None and sp[:3]==[[pos,pos+2,'shortPropertyAttributeClass'],[pos+2,pos+6,'propertyAttributeCount'],[pos+6,pos+8,'nullPropertyReference']]
            assert pos not in pr and pos not in sr;pr.add(pos);pos+=8;sp0=3
        else:
            assert pt in pr and pt not in sr and pt<pos and sp[0]==[pos,pos+2,'propertyAttributeObjectReference']
            if pt in inlineSources:links['inlinePropertyReference']+=1
            pos+=2;sp0=1
        stSpan=sp[sp0:];terminal=kind=='terminal'
        if terminal:assert stSpan[-1]==[hi-8,hi,'terminalZeroWordsUnknown'];stSpan=stSpan[:-1]
        if ns:
            assert st is None and stSpan==[[pos,pos+2,'shortStateAttributeClass'],[pos+2,pos+6,'stateAttributeCount'],[pos+6,pos+22,'stateAttributeWordsUnknown']]
            assert pos not in pr and pos not in sr;sr.add(pos)
        else:assert st in sr and st not in pr and st<pos and stSpan==[[pos,pos+2,'stateAttributeObjectReference']]
        assert sp[0][0]==lo and sp[-1][1]==hi and all(x[1]==y[0]for x,y in zip(sp,sp[1:]))
        if kind!='prior':
            if kind=='adjacent':bound(key,c,lo,hi,{('visualComponent.terminalWords','visualComponent.componentClassTag')})
            elif kind=='terminal':bound(key,c,lo,hi,{('visualComponent.terminalWords','<end>')})
            else:
                assert kind=='literalBoundary'and(h,i,hi)in fences
                bound(key,c,lo,hi,{('visualComponent.terminalWords','visualFaceWrapper.faceDeclaration')})
            add(key,lo,hi,sp);links[kind]+=1
        last+=2+np+ns
assert not headers and links==dict(newInlineHeader=2,inlineStateReference=9,inlinePropertyReference=21,adjacent=74,literalBoundary=3,terminal=4)
assert len(proposal)==209 and sum(counts.values())==572
left=dict(p['offsetNamespaces']);assert left['extracted']==6476205 and left['visualStatesOutside']==266012
left['extracted']-=572;left['visualStatesOutside']-=572
ledger=dict(through=2553,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'VisualStates':7706},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP370/ranges.json.gz','EXP374/ranges.json.gz','EXP546/original-ranges.json.xz','EXP546/sldprt-net-ranges.json.xz','EXP1283/check_expanded_visual.py','EXP327/ranges.json.gz','EXP614/ranges.json.gz','EXP317/component_appearance.py'):
    pins[k]=digest((S/k).read_bytes())
pins['EXP2549/original.json.xz']=digest(priorProof)
pins['EXP2552/original.json.xz']=digest(headerProof)
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
