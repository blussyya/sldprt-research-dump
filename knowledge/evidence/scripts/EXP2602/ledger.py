"""Verify the expanded physical signature census without changing the extracted atlas."""
import base64,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    prior=d['prior'].encode()
    proof=base64.b64decode(d['proof'])
    prev=[base64.b64decode(x)for x in d['previousProofs']]
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2601/ledger.json').read_bytes()
    proof=(D/'checked.json.xz').read_bytes()
    prev=[(S/f'EXP2601/{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='c54133ea822df641a72ffc00e79e4dbfbb073b20cdd5d86dedece9d2aebe9217'
assert digest(proof)=='18a43d4490fdbe8b18e9fc833de82def181fca96f7dc1943b67f462d8accd881'
assert tuple(map(digest,prev))==('748fe177efeb535a8f56b9be24ed1c914dea019d9c2c44e3449916e97e382bae','733a6ae7536baa2dac4e58305d31c5478d97cfe5f6b7abbcf11a6326109a085d')
p=json.loads(prior)
assert p['through']==2601 and p['offsetNamespaces']['extracted']==6386852
assert p['counts']=={}and p['extractedDelta']==[]and p['priorOverlaySpanCount']==27906
Q=json.loads(lzma.decompress(proof))
for mode,P,files,ole,n,a,b in zip(('original','net'),prev,(178,661),(39,339),(7895,28901),(5747,20233),(2148,8668)):
    W=Q['cohort'][mode]
    assert W['counts']==dict(modern=files,ole=ole,independentDirectory=files,entries=n,threeDistinctSignatures=files,trailingHeaderWord=files,knownCentralFixedTuple=n,knownLocalFixedTuple=n,orderedLocalOffsets=files,stampCopies=n)
    assert W['fixedL']=={'20,6,8,0':n}
    assert W['fixedC']=={'0,20,6,8,0,0,0,0,0':a,'0,20,6,8,0,0,0,1,0':b}
    older=json.loads(lzma.decompress(P))['rows']
    assert W['rows']==[[h,size,end,count,offsetHash]for h,c,size,end,count,distinct,stats,logStatus,offsetHash in older]
assert Q['keys']==dict(distinctKeys={'original':163,'net':495},distinctTriplets={'original':163,'net':495},combinedDistinctKeys=573,combinedDistinctTriplets=573,sameKeyMultiCohort=85,pairs={'original':15,'net':206,'cross':124,'originalSame':15,'netSame':206,'crossSame':124},conflict=[],differentKeysSameTriplet=0,differentKeyPairs=351196,componentCrossKeyPairs=[0,0,0])
ledger=dict(p,through=2602,priorLedgerSHA256=digest(prior))
pins={'EXP2601/ledger.json':digest(prior),'EXP2601/original.json.xz':digest(prev[0]),'EXP2601/net.json.xz':digest(prev[1])}
assert digest((S/'EXP186/atlas.json.xz').read_bytes())=='be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f'
pins['EXP186/atlas.json.xz']='be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f'
pins['reader-7fc7a2e/src/container/modern.js']='fe8b393301d0dd2c2af9c6138de950ca4ccb943b2f1528c451e9a2c148ea60f8'
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
