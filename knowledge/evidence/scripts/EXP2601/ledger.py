"""Record the physical metadata comparison without adding extracted ranges."""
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
    prior=(S/'EXP2600/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='e7dfc2dc2b08052dfc5d0a29b55251f108a3c2d712d239b76ed21f6e54b6f0fc'
assert tuple(map(digest,proofs))==('748fe177efeb535a8f56b9be24ed1c914dea019d9c2c44e3449916e97e382bae','733a6ae7536baa2dac4e58305d31c5478d97cfe5f6b7abbcf11a6326109a085d')
p=json.loads(prior)
assert p['through']==2600 and p['offsetNamespaces']['extracted']==6386852
O,N=[json.loads(lzma.decompress(b))for b in proofs]
for Q,files,ole,n,logs,nlog,stamps,logtests,valid in ((O,178,39,7895,178,8917,12796,7895,[2457,2641,1662,2650,4047]),(N,661,339,28901,659,38514,58088,28806,[7019,11975,5721,14560,14291])):
    C=Q['counts']
    expected=dict(modern=files,ole=ole,independentDirectory=files,filesWithHistoryTime=files,headerStreams=files,headerLogParsed=logs,headerLogRows=nlog,headerLogStamps=stamps,entries=n,exactLocalCentral=n,validDos=valid[0])
    if logs<files:expected['headerLogRefused']=files-logs
    assert C==expected
    assert sum(r[4]for r in Q['rows'])==n and len(Q['rows'])==files
    assert all(r[4]==r[6]['entries']==r[6]['copy']and r[7]in('parsed','refused')and len(r[8])==64 for r in Q['rows'])
    assert sum(r[4]for r in Q['rows']if r[7]=='parsed')==logtests
    assert len({r[0]for r in Q['rows']})==files
    for name,count in zip(('identity','nibbleRotateEachByte','reverseByteOrder','swapHalfWords','xorFileKey'),valid):
        assert Q['transformCounts'][name]==dict(tests=n,validDos=count,headerLogTests=logtests)
assert not {r[0]for r in O['rows']}&{r[0]for r in N['rows']}
counts=dict(p['priorOverlayMappedBytes'])
counts['CusProps']+=sum(p['counts'].values())
assert counts['CusProps']==85622
ledger=dict(p,through=2601,counts={},extractedDelta=[],priorLedgerSHA256=digest(prior),priorOverlayMappedBytes=counts,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(r[3])for r in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==27906
pins={'EXP2600/ledger.json':digest(prior)}
for name,expected in (
 ('EXP186/atlas.json.xz','be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f'),
 ('EXP210/header_logs.py','0b5883e8ab785d782a3619b3915f28ed139fb2b2614042886287a6a72c90014b'),
 ('EXP191/manager.py','7928b9c5e467e17a9fed742a70d973e49d40a2433c193ac67c20b4d5c35ad2f0')):
    assert digest((S/name).read_bytes())==expected
    pins[name]=expected
pins['reader-7fc7a2e/src/container/modern.js']='fe8b393301d0dd2c2af9c6138de950ca4ccb943b2f1528c451e9a2c148ea60f8'
pins['reader-7fc7a2e/src/container/history.js']='bcc9ec733372812d38021321e01cf1e4bfa586934f7306107e64e0e865f453e0'
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
