"""Audit final CMgr string copies within the previously verified literal-document windows."""
import base64,collections,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    prior=d['prior'].encode();older=d['older'].encode()
    proofs=[base64.b64decode(x)for x in d['proofs']]
    targets=[base64.b64decode(x)for x in d['targets']]
    windows=base64.b64decode(d['windows'])
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2607/ledger.json').read_bytes();older=(S/'EXP2606/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    targets=[(S/'EXP2606/original.json.xz').read_bytes(),b''.join((S/f'EXP2606/net.part{j:02}.xz').read_bytes()for j in range(2))]
    windows=(S/'EXP2606/windows.json.xz').read_bytes()
assert digest(prior)=='7075a322916bb13ef8f795a361a4ea4612076d127c22823529582a9d304dec11'
assert digest(older)=='7b60ce6ec805f8c35dec7ce666a415402b12b71877a5f617bc3ec846231c4dbe'
assert digest(windows)=='1a0e41d796dccc0fa2de15f35183d5d1f4c91af3aaf6944c63a606bcffbefc64'
assert tuple(map(digest,proofs))==('808cf0eba00bebc361f90b0d755486b0e654e1391942ae51d245c0fe5d6fa7ed','a33db6d748eb617fa81d061b1c1294bd5aa99f2bf19d835e61127c71ccdb449c')
assert tuple(map(digest,targets))==('bbd2c3d8c9c13d818598d2e9f02ee0ada7418c9b9e1f22212e20da366ca98345','8c642b5111b150fb54e9b67b9073ae7cf6259851e4a7a17a7f329f986bb0bbc4')
p=json.loads(prior);old=json.loads(older)
assert p['through']==2607 and p['priorLedgerSHA256']==digest(older)and p['offsetNamespaces']==old['offsetNamespaces']
assert not p['extractedDelta']and not p['counts']and p['priorOverlaySpanCount']==27954
assert sum(old['counts'].values())==742 and sum(len(r[3])for r in old['extractedDelta'])==48
W={(h,i,c,a,z,l,r,n)for h,i,c,a,z,l,r,n in json.loads(lzma.decompress(windows))}
assert len(W)==521
spent=collections.defaultdict(list)
for h,i,j,rr in old['extractedDelta']:
    assert j is None
    spent[h,i].extend([a,z,k]for a,z,k,*_ in rr)
delta=collections.defaultdict(list);proposal=[];counts=collections.Counter()
for mode,P,T,n,nonempty,matches,other,bytes_ in zip(('original','net'),proofs,targets,(12,95),(12,93),(11,78),(0,12),(198,866)):
    Q=json.loads(lzma.decompress(P));L=json.loads(lzma.decompress(T))
    expected=dict(emptyFirstTargets=n,nonemptyFinal=nonempty,sameNamedScope=nonempty,ownNamedNodeExact=matches,ownHeaderNameExact=matches,bothExact=matches,otherHeaderNameExact=other,bothExactAlsoOther=0,shiftTests=matches*12)
    if n!=nonempty:expected['emptyFinal']=n-nonempty
    assert Q['counts']==expected and not any(Q['shifted'].values())
    assert len(Q['rows'])==matches and len(Q['refused'])==n-matches
    assert sum(r[6]=='differentNamedScope'and r[-1]>0 for r in Q['refused'])==other
    targetsBy={(h,i,c,n,hs,a,z,tuple(window)):fields for h,i,c,n,hs,a,z,window,fields in L['rows']if fields[2][1]-fields[2][0]==4}
    assert len(targetsBy)==n
    total=0
    for h,i,c,n,hs,a,k,z,cid,q,nend,mh,hq,hend,hhs,window,siblings in Q['rows']:
        fields=targetsBy[h,i,c,n,hs,a,z,tuple(window)]
        assert fields[-1][1]<=k<z and z-k==nend-q==hend-hq and not siblings
        total+=z-k
        if mode=='original':
            lo,hi,l,r=window
            assert (h,i,c,lo,hi,l,r,n)in W and lo<=a<k<z<=hi
            assert not any(k<v and u<z for u,v,*_ in spent[h,i])and not any(k<v and u<z for u,v,*_ in delta[h,i])
            label='cmgrLiteralDocument.finalExactNamedMetadataCString'
            delta[h,i].append([k,z,label,2608,'plain']);counts[label]+=z-k
            proposal.append([h,i,k,z,label,'outside',window,[cid,q,nend,mh,hq,hend,hhs]])
    assert total==bytes_
assert len(proposal)==11 and sum(counts.values())==198
left=dict(p['offsetNamespaces']);assert left['extracted']==6386110 and left['cmgrOutside']==465673
left['extracted']-=198;left['cmgrOutside']-=198
ledger=dict(p,through=2608,offsetNamespaces=left,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())])
pins={'EXP2607/ledger.json':digest(prior),'EXP2606/ledger.json':digest(older),'EXP2606/windows.json.xz':digest(windows),'EXP2606/original.json.xz':digest(targets[0]),'EXP2606/net.part00.xz+net.part01.xz':digest(targets[1]),'EXP191/manager.py':digest((S/'EXP191/manager.py').read_bytes()),'EXP330/external_document_spans.py':digest((S/'EXP330/external_document_spans.py').read_bytes())}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
