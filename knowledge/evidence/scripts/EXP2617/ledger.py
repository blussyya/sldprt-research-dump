"""Audit the checked Net opaque family without changing the Original atlas."""
import sys,json,lzma,base64,collections
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin);prior=base64.b64decode(d['prior'])
    proof=base64.b64decode(d['proof']);source=base64.b64decode(d['source'])
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2616/ledger.json').read_bytes()
    proof=(D/'net.json.xz').read_bytes();source=(S/'EXP2546/net.json.xz').read_bytes()
assert digest(prior)=='b194db74e55809d7f770be553fab0028cd83404ee0779e67c83738e0ee0969f2'
assert digest(proof)=='8ded43db327e35f606b62c228f78161658c199487de68a168931e93df9a31814'
assert digest(source)=='8bac1db8a9b13c100b11822e8d8c1f2bc7ef24216ebaaaa38f9431189ae95dfa'
P=json.loads(lzma.decompress(proof));Q=json.loads(lzma.decompress(source))
assert P['counts']==dict(bytes=170,checkedPayloads=17,constantSuffixes=1,distinctNestedNameDigests=1,distinctPayloads=10,distinctTwoBytePrefixes=10,historyWordTests=119,pairShiftTests=17)
assert P['byCode']=={'9000':7,'10000':1,'11000':7,'12000':2}
assert P['digestMultiplicity']==[1,1,1,1,1,1,1,2,3,5]and P['zeroCounts']==[0,0,17,17,0,17,17,17,17,17]
assert P['distinctByteCounts']==[10,3,1,1,1,1,1,1,1,1]
assert not P['rows']and not any(P['shape'].values())and not P['timeMatches']and all(v==0 for v in P['shifted'].values())
known={(h,c,i,hs,tuple(tuple(x)for x in chunks))for h,c,i,n,xml,hs,chunks in Q['rows']if n==10 and not xml}
seen={(h,c,i,hs,tuple(tuple(x)for x in chunks))for h,c,i,hs,name,chunks in P['records']}
assert known==seen and len(seen)==17 and len({r[4]for r in P['records']})==1
assert sorted(collections.Counter(r[3]for r in P['records']).values())==P['digestMultiplicity']
p=json.loads(prior);assert p['through']==2616 and p['offsetNamespaces']['extracted']==6382394 and p['offsetNamespaces']['thirdPtySTGStoreOutside']==0
mapped=dict(p['priorOverlayMappedBytes']);mapped['ThirdPtySTGStore']+=sum(p['counts'].values());assert mapped['ThirdPtySTGStore']==946
ledger=dict(p,through=2617,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[],priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(x[3])for x in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==28691
pins={'EXP2616/ledger.json':digest(prior),'EXP2546/net.json.xz':digest(source)}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
