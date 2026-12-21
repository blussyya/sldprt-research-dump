import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(e,n):return json.load(lzma.open(p/f'EXP{e}'/n))
prior=read(1853,'detail-proof.xz')['frames']
primary={ (r['h'],r['stream'],r['frame']):r for r in prior if r['primary']['complete'] and r['primary']['size'] }
idx=lambda r:(r['h'],r['stream'],r['frame'])
assert len(primary)==10 and len({(r['h'],r['config'])for r in primary.values()})==6
rows=[r for r in read(1670,'scope.json.xz') if idx(r) in primary]
assert len(rows)==10
scope2098=read(2098,'proof.json.xz')['scope']
redacted={ (r[0],r[2],r[3]):r for r in scope2098 }
assert len(redacted)==289
join=[dict(h=r['h'],stream=r['stream'],frame=r['frame'],code=r['code'],config=r['config'],
 expanded=r['expandedDigest'],primary=r['primary'],prior2098=redacted[k][8])for k,r in primary.items()]
print(json.dumps({'scope':rows,'wanted':join}))
