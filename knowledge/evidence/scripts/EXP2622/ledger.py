"""Keep the alternate-property name-ID coincidences outside the atlas."""
import sys,json,lzma,base64
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin);prior=base64.b64decode(d['prior'])
    P=[base64.b64decode(v)for v in d['proofs']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2621/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='d848e12bbfe613c8463e4de6c99703aa163701cf6b1fb9096d9e9a2a2adca18b'
assert list(map(digest,P))==["87301bc51cb0fe469f0409b1ac2e7c381e8015b5dc85623af5a83fea22ede845","b9a14260a165d3f1727ef6d432c48e52c9dab995c1491b714ef1f482ee87e22a"]
for P0,ns,files,ord0,id0,pos,other,distinct,mostCommon,repeats in zip(P,(68,212),(21,66),(53,182),(68,198),(15,45),(18,54),(2,3),(38,108),(0,2)):
    D=json.loads(lzma.decompress(P0));C=D['counts']
    assert C['intervals']==ns and C['files']==C['xmlFiles']==files and C['checkedOrdinals']==ord0
    assert C['previousDocumentId']==C['nextDocumentId']==id0 and C['wordTests']==ns*11
    assert C['firstU32NextDocMatch']==C['strictDocumentCopy']==pos and C['matchesAnotherDocumentId']==other
    assert C['distinctPositiveIds']==C['distinctPositiveNames']==1 and C['distinctCandidateWords']==distinct and C['mostCommonCandidateCount']==mostCommon
    assert C['uniqueCandidateDocumentId']==pos+other and C['shiftTests']==4*pos
    assert not C['alsoOtherDocumentName']and not C['samePreviousName']and not any(D['shifted'].values())
    assert C.get('repeatedNameGroups',0)==repeats and not C.get('repeatedNamePositiveGroups',0)
    assert D['matches']==[[2,0,'nextDocumentId',pos],[4,0,'nextDocumentId',pos]] and not D['innerWitness']and not D['innerRows']
    assert len(D['checked'])==ns and len(D['positive'])==pos
    checked={(h,i,c,n,hs,lo,hi,a)for h,i,c,n,hs,lo,hi,a,z,k,j,o,nx,pv in D['checked']}
    assert len(checked)==ns
    for h,i,c,n,hs,lo,hi,x,y,a,z,xml,k,j,o in D['positive']:
        assert (h,i,c,n,hs,lo,hi,a)in checked and x<lo<a<z<=hi and y==hi+8 and z==a+4 and hi-a==12
p=json.loads(prior);assert p['through']==2621 and p['offsetNamespaces']['extracted']==6382376 and not p['counts']and not p['extractedDelta']
ledger=dict(p,through=2622,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[])
pins={'EXP2621/ledger.json':digest(prior),
'EXP2544/original.json.xz':'57ee20d46b0dcd0f4dedaddacf57a71bb744b6776cf6602dcc2f16c992b9ca04',
'EXP2544/net.json.xz':'8b441ef996596018b24571cb02dc43606e43d0ffc1dbba8dfde9c2a5fd06a767',
'EXP2534/original.json.xz':'5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8',
'EXP2534/net.json.xz':'8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da',
'EXP2539/original.json.xz':'5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578',
'EXP2539/net.json.xz':'f5450ccf5e6b2e52c61aff5797ce4ad5b00c91c51bd0b7c081b5e6b0fb29d925'}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
