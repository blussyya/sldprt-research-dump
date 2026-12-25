"""Verify the OLE directory census against the original physical atlas."""
import base64,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    prior=d['prior'].encode()
    proofs=[base64.b64decode(x)for x in d['proofs']]
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2602/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='21f6ebf4d2ce6c33b8f0cb77b3a7b18d74a5075868aca7cabc5ff11c89ac101c'
assert tuple(map(digest,proofs))==('b58e38291161277d0db26f6ab105cb219388a621a00fb58cfdceb21218c8a168','64e55dca74d33dd3150ac5da1edff1dff230f360ae53e56719969f75acb30fdb')
p=json.loads(prior);assert p['through']==2602 and p['offsetNamespaces']['extracted']==6386852 and p['counts']=={}and p['extractedDelta']==[]
A=(S/'EXP186/atlas.json.xz').read_bytes()
assert digest(A)=='be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f'
A=lzma.decompress(A);assert digest(A)=='a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c'
atlas={h:q for h,q in json.loads(A).items()if q[1]=='ole'}
def merge(rows):
    out=[]
    for a,z in sorted(rows):
        assert a<z
        if out and out[-1][1]==a:out[-1][1]=z
        else:
            assert not out or out[-1][1]<a
            out.append([a,z])
    return out
O,N=[json.loads(lzma.decompress(b))for b in proofs]
assert not {r[0]for r in O['rows']}&{r[0]for r in N['rows']}
for Q,files,skip,n,storage,stream,tn,ascii,heights,empty,fails,bytes_ in (
    (O,39,178,1534,303,1192,241,202,218,101,23,208384),
    (N,339,661,15490,3061,12090,2529,2190,1785,871,744,2076672)):
    assert Q['counts']==dict(ole=files,exactDirectoryAgreement=files,entries=n,completeReachability=files,treeEdges=n-files,historyTimeFiles=files,modernSkipped=skip)
    assert Q['sibling']==dict(nonemptyChildTree=tn,blackRoot=tn,noRedAdjacency=tn,equalBlackHeight=heights,asciiTree=ascii,orderedAsciiTree=ascii,emptyChildTree=empty)
    assert len(Q['siblingRefused'])==fails and all(r[-1]=='unequalBlackHeight'for r in Q['siblingRefused'])
    assert not Q['refused'] and len(Q['rows'])==files
    assert sum(r[4]for r in Q['rows'])==n
    assert sum(r[3]*len(r[-1])for r in Q['rows'])==bytes_
    B=Q['byType']
    for k,m in [('1',storage),('2',stream),('5',files)]:
        assert all(B[k][x]==m for x in ('entries','nameTerminator','stateZero','binaryColor'))
    assert B['2']==dict(entries=stream,nameTerminator=stream,clsidZero=stream,stateZero=stream,binaryColor=stream,createdZero=stream,modifiedZero=stream)
    assert all(B['1'][k]==storage for k in ('clsidZero','createdNonzero','modifiedNonzero','createdInDateRange','modifiedInDateRange','modifiedNoLaterThanRoot'))
    assert B['5']['createdZero']==B['5']['modifiedNonzero']==B['5']['modifiedInDateRange']==files and B['5']['clsidZero']==1
    assert all(not B[k].get(t+'ExactHistory',0)for k in ('1','2','5')for t in ('created','modified'))
    assert len(Q['timeRefused'])==(0 if Q is O else 1)
    assert B['1']['orderedTimeWords']==storage-len(Q['timeRefused'])
    if Q is O:
        assert B['1']['createdFloorHistory']==6 and B['1']['modifiedFloorHistory']==5 and B['5']['modifiedFloorHistory']==1
        assert B['1']['equalTimeWords']==145
    else:
        assert B['1']['createdFloorHistory']==136 and B['1']['modifiedFloorHistory']==84 and B['5']['modifiedFloorHistory']==7
        assert B['1']['equalTimeWords']==1109 and B['1']['createdSwappedWordDateRange']==9 and B['1']['modifiedSwappedWordDateRange']==3
for h,n,v,ss,entries,nchain,c,reason,depth,meta,offsetHash,chain in O['rows']:
    version,container,size,spans,*_=atlas.pop(h)
    assert (container,size)==('ole',n)
    assert nchain==len(chain)==len(set(chain))
    assert merge([[(j+1)*ss,(j+2)*ss]for j in chain])==merge([[a,z]for a,z,k,*_ in spans if k=='directory'])
assert not atlas
ledger=dict(p,through=2603,priorLedgerSHA256=digest(prior))
pins={'EXP2602/ledger.json':digest(prior),'EXP186/atlas.json.xz':'be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f','reader-7fc7a2e/src/container/ole.js':'6c3c814285735dd7f6e0838137bf0092accd93fa9351f262b70d1f21f59b353f','reader-7fc7a2e/src/container/history.js':'bcc9ec733372812d38021321e01cf1e4bfa586934f7306107e64e0e865f453e0'}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
