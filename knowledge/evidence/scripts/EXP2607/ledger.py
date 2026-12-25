"""Verify copied metadata witnesses without changing previously mapped CString ranges."""
import base64,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    prior=d['prior'].encode()
    proofs=[base64.b64decode(x)for x in d['proofs']]
    targets=[base64.b64decode(x)for x in d['targets']]
    sources=[base64.b64decode(x)for x in d['sources']]
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2606/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    targets=[(S/'EXP2606/original.json.xz').read_bytes(),b''.join((S/f'EXP2606/net.part{j:02}.xz').read_bytes()for j in range(2))]
    sources=[(S/f'EXP2565/{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='7b60ce6ec805f8c35dec7ce666a415402b12b71877a5f617bc3ec846231c4dbe'
assert tuple(map(digest,proofs))==('c9740c18f59f49ae05ef25499fbe1b06ab0bb00071b109028ffd9f03b9d870f2','cf356b58928284fe9de4f7e3300ab22d2e535ba1bd09b598eab48e40ea4a594c')
assert tuple(map(digest,targets))==('bbd2c3d8c9c13d818598d2e9f02ee0ada7418c9b9e1f22212e20da366ca98345','8c642b5111b150fb54e9b67b9073ae7cf6259851e4a7a17a7f329f986bb0bbc4')
assert tuple(map(digest,sources))==('dd07d2d9b128f412318a62b3443d039f949d9c652023523c7897d8c51b85aaec','97144ddd964e150ebf3cfdcd3c10a33ceb89696166181936da9efebb720041cb')
p=json.loads(prior)
assert p['through']==2606 and p['offsetNamespaces']['extracted']==6386110
witnesses=[]
for mode,P,T,H,n,ns,matches,others,collisions,missing,bytes_ in zip(('original','net'),proofs,targets,sources,(12,95),(166,757),(11,36),(4,77),(4,30),(0,16),(176,402)):
    Q,L,R=[json.loads(lzma.decompress(b))for b in(P,T,H)]
    expected=dict(emptyFirstTargets=n,typedHeaderStrings=ns,sameFileWitness=n-missing,exactSameFileCopy=matches,sameFileMismatch=n-missing-matches,otherFileMatches=others,sameFileCopyAlsoOtherFile=collisions,shiftTests=matches*8)
    if missing:expected['noSameFileWitness']=missing
    assert Q['counts']==expected and not any(Q['shifted'].values())
    W={(h,i,c,f[3][0],f[3][1],hs)for h,i,c,size,hs,a,z,b,f in L['rows']if f[2][1]-f[2][0]==4}
    Sidx={(h,c,i,a,z)for h,c,i,_,a,z,*_ in R['rows']}
    assert len(W)==n and len(Sidx)==ns and len(Q['rows'])==n-missing
    count=0;total=0
    for h,i,c,a,z,hs,j,l,r,ss,equal,alternative in Q['rows']:
        assert (h,i,c,a,z,hs)in W and (h,c,j,l,r)in Sidx
        if equal:
            assert z-a==r-l
            total+=z-a;count+=1
            if mode=='original':
                assert any(hh==h and ii==i and any(x==a and y==z and k=='cmgrLiteralDocument.secondOpaqueUnicodeCString'for x,y,k,*_ in rr)for hh,ii,jj,rr in p['extractedDelta'])
                witnesses.append([h,i,a,z,j,l,r,alternative])
    assert count==matches and total==bytes_
assert len(witnesses)==11
mapped=dict(p['priorOverlayMappedBytes']);mapped['CMgr']+=sum(p['counts'].values());assert mapped['CMgr']==40378
ledger=dict(p,through=2607,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[],priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(r[3])for r in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==27954
pins={'EXP2606/ledger.json':digest(prior),'EXP2606/original.json.xz':digest(targets[0]),'EXP2606/net.part00.xz+net.part01.xz':digest(targets[1]),'EXP2606/net.part00.xz':'aef654502863bd9ac8273fe1b5400ef777e3dc55907d9c1c0d6c350a882994a3','EXP2606/net.part01.xz':'c1e349a2e2aec3c6f4476bb6556d34278577476375dd162581475dc45afd4253','EXP2565/original.json.xz':digest(sources[0]),'EXP2565/net.json.xz':digest(sources[1]),'EXP191/manager.py':digest((S/'EXP191/manager.py').read_bytes())}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins,witnesses=witnesses),sort_keys=True,separators=(',',':')))
