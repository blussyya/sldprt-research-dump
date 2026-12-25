"""Record the negative journal-name document comparison without changing the atlas."""
import sys,json,lzma,base64
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin);prior=base64.b64decode(d['prior']);P=[base64.b64decode(v)for v in d['proofs']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2631/ledger.json').read_bytes();P=[(D/f'{m}.json.xz').read_bytes()for m in('original','net')]
assert digest(prior)=='e7494af6c4898fc84d5b6610d5555e1bfc1a0587f7e89d2189edb0f1058c226f'
assert tuple(map(digest,P))==('277c794a9f7e2b04fd9fc5edb17adfb55cf62084100dcd1f3f082981861444e9','9a6cac2dfc9d0821cea098e121cbbca4e6d279776a35ff62c6042048fc997c14')
for b,n,header,owner,cfg,distinct,common in zip(P,(205,939),(131,871),(47,409),(201,939),(7,6),(163,883)):
    d=json.loads(lzma.decompress(b));C=d['counts']
    assert C['checkedJournals']==C['nonemptyJournal']==n and not C['journalHasDirectory']and not C['journalHasPartSuffix']
    assert d['eligible']==dict(cmgrDocumentOwnerPrefix=owner,configurationNameControl=cfg,headerFileDefinitionString=header)
    assert not d['exact']and not d['stem']and not d['distinctMatches']and not d['rows']and not d['shifted']
    assert d['distinctJournalEncodings']==distinct and d['mostCommonJournalCount']==common and C['sameAsFirstJournal']==common
    assert sum(d['journalLengths'].values())==n and not d['singleJournalDigest']and not any(d['knownLiteral'].values())
p=json.loads(prior);assert p['through']==2631 and p['offsetNamespaces']['extracted']==6337421 and p['counts']=={'definitionJournalTail.middleZeroBandUnknown':13583}
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['Definition']+=13583
ledger=dict(p,through=2632,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+1114,priorOverlayMappedBytes=priorBytes,counts={},extractedDelta=[])
pins={'EXP2631/ledger.json':digest(prior),'EXP2596/original.json.xz':'3ac394014d4ad47746a875e2aa9c6d13be9980a760c86a9ca1a348fd13622c8a','EXP2596/net.json.xz':'41101ecb7a66632ea0cde266e2284e45058fd1824d0be32038ce5a65f8eb3129','EXP2531/original.json.xz':'c8fb7de4bae8fb72f25c96b0fa74c1498f598bfb3db9b5d51494c5bbe7c3d8ac','EXP2531/net.json.xz':'c090dc73dcf9534e01eb41476aa005deb3b2c86a9c2dbf75edcf8c64831ee73f'}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
