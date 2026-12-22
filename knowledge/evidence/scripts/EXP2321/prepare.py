import json
import lzma
import sys
from pathlib import Path
s,d,t=map(Path,sys.argv[1:])
c=json.loads((d/'cohort.json').read_bytes())
prior=json.loads((s/'EXP2313/proof.json').read_bytes())
r0,=[r for r in prior if r['h']==c['h']]
for k in ('h','config','ordinaryLocalBodiesStreamDigest'):
    assert r0[k]==c[k]
assert c['archive']==[r0['archive'][i] for i in (1,38,39,40)]
identities=[dict(h=r['h'],frame=a['frame'],identity=a['certifiedArchiveIdentity'])
            for r in prior for a in r['archive'] if a['certifiedArchiveIdentity']]
assert identities==json.loads((d/'prior-e2313.json').read_bytes())
a=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
r,=[r for r in a if r['h']==c['h']]
assert r['sel']['selected']==c['config']==0 and r['code']==15000
reg=dict(h=c['h'],frames=[x['frame'] for x in c['archive']],stream=c['ordinaryLocalBodiesStreamDigest'])
(t/'scope').write_text(json.dumps(dict(screen='bounded native planar sheet trim roster',basis='EXP2313',rows=[r],registry=reg)))
src=(s/'EXP2048/replay-archive.cjs').read_text()
src=src.replace('function parseLocal(data){',(d/'inspect.inc').read_text()+'\nfunction parseLocal(data){\n assert.equal(sha(data),scope.registry.stream);')
src=src.replace('refusal:!g,scope:g?bodyData(g.nodes,false):null','refusal:!g,scope:g?bodyData(g.nodes,false):null,trimProbe:scope.registry.frames.includes(sha(bytes))?probe(bytes,g):null')
(t/'read.cjs').write_text(src)
