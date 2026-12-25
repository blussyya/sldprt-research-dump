"""Audit the four guarded prefix zero runs against the prior Original atlas."""
import base64,collections,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    lines=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        lines.append(l.strip())
    d=json.loads(''.join(lines));older=[base64.b64decode(v)for v in d['older']]
    proofs=[base64.b64decode(v)for v in d['proofs']]
    scope=base64.b64decode(d['scope'])
else:
    D=Path(sys.argv[2]).resolve()
    older=[(S/f'EXP{n}/ledger.json').read_bytes()for n in range(2606,2611)]
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'original-windows.json.xz').read_bytes()
assert list(map(digest,older))==["7b60ce6ec805f8c35dec7ce666a415402b12b71877a5f617bc3ec846231c4dbe","7075a322916bb13ef8f795a361a4ea4612076d127c22823529582a9d304dec11","f1f58dcdfda07dbbc287ec1e8441ee4e20aa9fb7a4ca358de5ed6605a8d50c8b","9c790d9371a75f03c62f43b3db5d344e3b170c0f82cb30c4b942e2aed4eee7fc","41176f516fb83ed5fe2bb1e0f1721ffce38d97aad83eba331476fd09541fd332"]
assert list(map(digest,proofs))==["4b06b4420d9e1978b074a7b032a41cc6568d273dd82837c48bc509a8ccd5957d","6cf723e203d6599b668a02bdc52db2a44435452cfaae7abf857a1f0d529c8d42"]
assert digest(scope)=='44aee29bf23b745d875f8dca714f8a267d51b7259ca953732918029770d293a9'
raw=lzma.decompress(scope);assert digest(raw)=='c1251864fe21bad7b02d7146e535e08da396752680b6228888acbf0306502d7c'
G=json.loads(raw)
assert len(G)==319 and len({x[0]for x in G})==178
windows={(h,i,c,a,z,n):(l,r)for h,i,c,a,z,l,r,n in G}
assert len(windows)==319 and all(z-a==18 for h,i,c,a,z,n in windows)
assert collections.Counter(windows.values())=={('cmgrRoot.managerLiteralClass','cmgrStart.emptyCString'):141,('cmgrStart.emptyCString','cmgrStart.zeroBandUnknown'):178}
spent=collections.defaultdict(list);layers=list(map(json.loads,older));p=layers[-1]
for k,layer in enumerate(layers):
    assert layer['through']==2606+k
    if k:assert layer['priorLedgerSHA256']==digest(older[k-1])
    for h,i,j,rr in layer['extractedDelta']:
        assert j is None
        spent[h,i].extend([a,z,k]for a,z,k,*_ in rr)
assert p['offsetNamespaces']['extracted']==6385879 and p['offsetNamespaces']['cmgrOutside']==465442
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
for mode,P,ef,es,refused in zip(('original','net'),proofs,(141,418),(178,883),(0,2)):
    Q=json.loads(lzma.decompress(P));C=Q['counts']
    assert C['firstScope']==ef and C['secondScope']==es and C['firstWidth147']==ef+refused
    assert C['firstBytes']==13*ef and C['secondBytes']==4*es and len(Q['refused'])==refused
    assert C['firstDistinctBlocks']==1 and C['secondDistinctBlocks']==2 and C['secondVariableOffsets']==1
    assert C['firstShiftTests']==8*ef and C['secondShiftTests']==8*es
    assert C['firstPairShiftTests']==4*ef and C['secondPairShiftTests']==4*es
    assert Q['shifted']==dict(first=0,firstPair=0,second=es,secondPair=0)
    assert len(Q['rows'])==2*(ef+es)
    groups=collections.defaultdict(list)
    for h,i,c,n,hs,a,z,x,y,role in Q['rows']:
        assert z-a==18 and 0<=a<=x<y<=z<=n
        groups[h,i,c,a,z,n,role].append([x-a,y-a])
        if mode=='original':
            key=h,i,c,a,z,n
            assert key in windows and windows[key]==( ('cmgrRoot.managerLiteralClass','cmgrStart.emptyCString') if role=='first' else ('cmgrStart.emptyCString','cmgrStart.zeroBandUnknown'))
            assert not any(x<v and u<y for u,v,*_ in spent[h,i])
            used.add(key);label='cmgrStart.zeroBandUnknown'
            counts[label]+=y-x;delta[h,i].append([x,y,label,2611,'plain']);proposal.append([h,i,x,y,label,'outside',[a,z,*windows[key]],[role,hs]])
    for (*_,role),ranges in groups.items():
        assert sorted(ranges)==([[0,9],[14,18]]if role=='first'else[[3,5],[14,16]])
    assert len(groups)==ef+es
assert used==set(windows)and len(proposal)==638 and sum(counts.values())==2545
for rr in delta.values():
    rr.sort();assert all(a[1]<=b[0]for a,b in zip(rr,rr[1:]))
left=dict(p['offsetNamespaces']);left['extracted']-=2545;left['cmgrOutside']-=2545
mapped=dict(p['priorOverlayMappedBytes']);assert not p['counts']and not p['extractedDelta']and mapped['CMgr']==40609
ledger=dict(p,through=2611,priorLedgerSHA256=digest(older[-1]),counts=dict(counts),extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left,priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount'])
pins={f'EXP{n}/ledger.json':digest(b)for n,b in zip(range(2606,2611),older)}
pins.update({'Original CMgr gap selection through EXP2605':digest(scope),'Original CMgr full remaining rank through EXP2605':'413e0f7e463cc7de2bbc93cf7707823be6092707e468f0119aecad12b31a1ad4'})
for mode,P in zip(('original','net'),proofs):
    pins.update({f'EXP{n}/{mode}.json.xz':h for n,h in zip((2588,2589),json.loads(lzma.decompress(P))['priorProofSHA256'])})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
