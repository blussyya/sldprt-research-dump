"""Record the negative document-metadata source comparison without changing the atlas."""
import sys,json,lzma,base64
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin);prior=base64.b64decode(d['prior']);P=[base64.b64decode(v)for v in d['proofs']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2627/ledger.json').read_bytes();P=[(D/f'{m}.json.xz').read_bytes()for m in('original','net')]
assert digest(prior)=='684d0027f011f37180a3eae6111ea95e3908f1947816edf26b65c08d3b788c0c'
assert tuple(map(digest,P))==('b5062c9f00538bc6050c076a8f045c17a026a03b5b3e37ec316c70e09cfb8f71','17f566486effb749d0841a10a09277449aeacd365ec2ba62e74b9fe30ed25a1c')
for mode,b,n,ms,cfg,dirHit,stampHit,nh in zip(('original','net'),P,(214,992),(210,992),(210,983),(1,3),(0,3),(1,6)):
    d=json.loads(lzma.decompress(b));C=d['counts'];E=d['eligible'];M=d['matches'];K=d['compatible']
    assert C==dict(checkedHeaders=n,configCountReadable=cfg,modelStampsReadable=ms)
    assert E['configurationHeaderCount']==cfg and E['directoryStreamCount']==n and E['historyItemCount']==E['historyDistinctVersionCount']==n
    assert all(E[f'modelStamps{k}@{a}']==ms for a in(0,4,8)for k in('U32','High16','Low16'))
    assert K['modelStampsU32@0']==0 and K['modelStampsU32@4']==K['modelStampsU32@8']==ms
    assert K['modelStampsHigh16@0']==ms and K['modelStampsHigh16@4']==K['modelStampsHigh16@8']==0
    assert all(K[f'modelStampsLow16@{a}']==ms for a in(0,4,8))
    expected={'directoryStreamCount':dirHit}
    if stampHit:expected.update({'modelStampsU32@8':stampHit,'modelStampsLow16@8':stampHit})
    assert M==expected and d['distinctMatchingValues']==expected and not any(d['shiftedTargetMatches'].values())
    assert len(d['rows'])==nh and 'coreXmlRevision'not in E
    assert sum(d['unavailable'].get(k,0)for k in('noUniqueCoreXml','noUniqueNumericCoreRevision','coreXmlRefused'))==n
    assert all(z-a==4 and hit for h,i,c,n0,hs,a,z,hit in d['rows'])
p=json.loads(prior);assert p['through']==2627 and p['offsetNamespaces']['extracted']==6379936 and p['counts']=={'legacyHeader.directExternalLeadExactMetadataPattern':6,'legacyHeader.postLogSecondWordUnknownLE32':12}
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['Header']+=18
ledger=dict(p,through=2628,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+4,priorOverlayMappedBytes=priorBytes,counts={},extractedDelta=[])
pins={'EXP2627/ledger.json':digest(prior),'EXP2620/original.json.xz':'d013a5a515d5354f6659d3d7752e28a60bdd7082236f9d1db7ba22541bfdf8df','EXP2620/net.json.xz':'d338773c2633c62cef9934e6a5341c36c830ffda6dc4eabada343dfd67286fd4'}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
