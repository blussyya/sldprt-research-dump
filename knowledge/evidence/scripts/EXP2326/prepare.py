import json
import lzma
import sys
from pathlib import Path
s,d,t=map(Path,sys.argv[1:])
c=json.loads((t/'cohort.json').read_bytes())
a=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
r,=[r for r in a if r['h']==c['h']]
assert r['sel']['selected']==c['config']==0 and r['code']==15000
reg=dict(h=c['h'],frames=[x['frame'] for x in c['archive']],stream=c['ordinaryLocalBodiesStreamDigest'])
(t/'scope').write_text(json.dumps(dict(screen='bounded native planar sheet trim roster',basis='EXP2313',rows=[r],registry=reg)))
src=(s/'EXP2048/replay-archive.cjs').read_text()
src=src.replace('function parseLocal(data){',(d/'inspect.inc').read_text()+'\nfunction parseLocal(data){\n assert.equal(sha(data),scope.registry.stream);')
src=src.replace('refusal:!g,scope:g?bodyData(g.nodes,false):null','refusal:!g,scope:g?bodyData(g.nodes,false):null,trimProbe:scope.registry.frames.includes(sha(bytes))?probe(bytes,g):null')
(t/'read.cjs').write_text(src)
