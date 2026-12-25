"""Audit the exact three-byte metadata trailer copy within previously checked windows."""
import base64,collections,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin);prior=d['prior'].encode()
    older=[x.encode()for x in d['older']]
    proofs=[base64.b64decode(x)for x in d['proofs']]
    inputs=[[base64.b64decode(x)for x in row]for row in d['inputs']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2608/ledger.json').read_bytes()
    older=[(S/f'EXP{n}/ledger.json').read_bytes()for n in (2606,2607)]
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    inputs=[[(S/f'EXP{n}/{m}.json.xz').read_bytes()for n in (2607,2608,2565)]for m in ('original','net')]
assert digest(prior)=='f1f58dcdfda07dbbc287ec1e8441ee4e20aa9fb7a4ca358de5ed6605a8d50c8b'
assert tuple(map(digest,older))==('7b60ce6ec805f8c35dec7ce666a415402b12b71877a5f617bc3ec846231c4dbe','7075a322916bb13ef8f795a361a4ea4612076d127c22823529582a9d304dec11')
assert tuple(map(digest,proofs))==('6c13a41b1705ed8ec362835b2290ccdb94b71d3b652cd9c8278374ed789815ce','8b1272cae56265b388620123a4f4ae1d5b6278d2b80e8ea6ea89280cde2f7176')
p=json.loads(prior);o,q=map(json.loads,older)
assert p['through']==2608 and p['priorLedgerSHA256']==digest(older[1]) and q['priorLedgerSHA256']==digest(older[0])
assert not q['extractedDelta']and not q['counts']and p['offsetNamespaces']['extracted']==6385912
spent=collections.defaultdict(list)
for layer in (o,p):
    for h,i,j,rr in layer['extractedDelta']:
        assert j is None
        spent[h,i].extend([a,z,k]for a,z,k,*_ in rr)
delta=collections.defaultdict(list);proposal=[];counts=collections.Counter();pins={'EXP2608/ledger.json':digest(prior),'EXP2606/ledger.json':digest(older[0]),'EXP2607/ledger.json':digest(older[1])}
for mode,P,raw,ns,allSecond,noFinal in zip(('original','net'),proofs,inputs,(11,31),(11,36),(0,5)):
    Q=json.loads(lzma.decompress(P));assert Q['priorProofSHA256']==list(map(digest,raw))
    C,F,H=[json.loads(lzma.decompress(x))for x in raw]
    for n,b in zip((2607,2608,2565),raw):pins[f'EXP{n}/{mode}.json.xz']=digest(b)
    expected=dict(secondStringCopies=allSecond,bothMetadataWitnesses=ns,sourceGuard=ns,sourceFirstEmpty=ns,shortTagBitsEqual=0,exactThreeByteCopy=ns,shiftTests=ns*8)
    if noFinal:expected['noFinalNameWitness']=expected['noFinalTrailerCopy']=noFinal
    assert Q['counts']==expected and len(Q['rows'])==ns and not any(Q['shifted'].values())and not Q['refused']
    copies={(h,i,c,z,hs,j,r,ss)for h,i,c,a,z,hs,j,l,r,ss,eq,nOther in C['rows']if eq}
    finals=collections.defaultdict(list)
    for h,i,c,n,hs,a,k,z,cid,q,nend,mh,hq,hend,hhs,window,other in F['rows']:finals[h,i].append([a,k,z,window])
    headers={(h,c,i,r,stop)for h,c,i,a,l,r,stop,*_ in H['rows']}
    for h,i,c,n,hs,a,z,j,r,stop,ss,window,firstEmpty,sameTag in Q['rows']:
        assert firstEmpty and not sameTag and z-a==3 and stop-r==3
        assert (h,i,c,a,hs,j,r,ss)in copies and(h,c,j,r,stop)in headers
        assert len([f for f in finals[h,i]if f[0]<a<z<=f[1]and f[3]==window])==1
        if mode=='original':
            lo,hi,lrr,rrr=window
            assert lo<=a<z<=hi and any(y==a and k=='cmgrLiteralDocument.secondOpaqueUnicodeCString'for x,y,k in spent[h,i])
            assert not any(a<v and u<z for u,v,*_ in spent[h,i])
            k='cmgrLiteralDocument.exactHeaderTrailerCopyUnknown'
            delta[h,i].append([a,z,k,2609,'plain']);counts[k]+=3
            proposal.append([h,i,a,z,k,'outside',window,[j,r,stop,ss]])
assert len(proposal)==11 and sum(counts.values())==33
left=dict(p['offsetNamespaces']);assert left['extracted']==6385912 and left['cmgrOutside']==465475
left['extracted']-=33;left['cmgrOutside']-=33
mapped=dict(p['priorOverlayMappedBytes']);mapped['CMgr']+=sum(p['counts'].values());assert mapped['CMgr']==40576
ledger=dict(p,through=2609,offsetNamespaces=left,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(x[3])for x in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==27965
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
