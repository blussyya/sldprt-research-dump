"""Replay just the E2324 exceptions and the two explicit modifier controls."""
import json
import lzma
from pathlib import Path
import sys

S,W,T=map(Path,sys.argv[1:])
q=json.loads((W/'proof.json').read_text())
selected={}
for r in q['rows']:
    for a in r['archive']:
        if a['verdict']=='modifierMismatch' or r['h'].startswith('a4ecc6f5'):
            selected[r['h'],a['frame'][0]]=a['frame']
assert len(selected)==41 and len({k[0] for k in selected})==4
rows=[f for f in json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames'] if (f['h'],f['offsets'][0]) in selected]
assert len(rows)==41
for f in rows:
    assert f['offsets']+[f['expandedDigest']]==selected[f['h'],f['offsets'][0]]
(T/'frames.json').write_text(json.dumps(dict(frames=rows)))
src=(S/'EXP2056/read.cjs').read_text()
a="const b=Buffer.from(q.out[0].body);assert(sha(b)===f.expandedDigest);"
t=" const E=B.subarray(Math.max(0,a-1024),a);"
assert src.count(a)==1
src=src.replace(a,a+t)
f=(S/'EXP2210/prepare.py').read_text()
begin=f.index("function faceNames(bytes,g){")
end=f.index('"""',begin)
extra=f[begin:end]
assert src.count('function kw(b){')==1
src=src.replace('function kw(b){',extra+'function kw(b){')
src=src.replace("attr:A2,feature:", "entryPrefix:[a-E.length,E.toString('base64')],nativeFaceClocks:faceNames(b,g),attr:A2,feature:")
src=src.replace("x.frames.length,0),289","x.frames.length,0),41")
assert "x.frames.length,0),41" in src
(T/'read.cjs').write_text(src)
