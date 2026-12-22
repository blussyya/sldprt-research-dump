from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
q,=[r for r in json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows'] if r['h'].startswith('cdc930cf')]
h=q['h']
assert (q['group'],q['code'],q['sel']['selected'],q['native']['faces'],q['native']['bodies'])==('net',9000,0,176,3)
rows=json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((p/'EXP1552').glob('proof.part*.xz')))))
cut=[r for r in rows if r.get('h')==h and r.get('status')=='bound 3D B_CURVE' and r.get('completeUnguardedDomainAtVertices') and any(x.get('exact') is True for x in r.get('finiteIdentitySupports',[]))]
assert {r['edge'] for r in cut}=={379,909}
u=json.load(lzma.open(p/'EXP1561/proof.json.xz'))['rows']
assert all(any(x['h']==h and x['edge']==r['edge'] and x['inputDigest']==r['inputDigest'] and x['endpointsUnique'] for x in u) for r in cut)
pin,=[r for r in json.load(lzma.open(p/'EXP2271/net.json.xz')) if r['h']==h]
assert pin['status']=='complete'
print(json.dumps({'rows':[q|dict(prior=cut,pin=pin)]}))
