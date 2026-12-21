import hashlib,json,lzma,sys
from pathlib import Path
s=Path(sys.argv[1]); x=json.load(sys.stdin); f=[r for r in x['frames'] if r['sense']]
assert len(x['frames'])==289 and len(f)==48 and sum(len(r['sense']) for r in f)==4037
old=json.loads(lzma.decompress((s/'EXP1768/proof.json.xz').read_bytes()))['counts']
assert old['parameterOrder.B_CURVE.1']==207 and old['earlierEndpointResult.1706.exact']==60
delta=[[r['h'][:8],r['stream'],r['frame'],[[a,a+1,'localB_CURVE.sense.literalPlusOctet',1785,'plain'] for a in r['sense']]] for r in f]
blob=(json.dumps(delta,separators=(',',':'))+'\n').encode()
assert hashlib.sha256(blob).hexdigest()=='46f500e2ad497a4da14b0a58a737ea800b89691789f101ef6e6fdd038b172daf'
assert sum(r['compound'] for r in f)==0 and sum(r['isolated'] for r in f)==42
sys.stdout.buffer.write(blob)
