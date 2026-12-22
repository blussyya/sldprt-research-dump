"""Replay the E2324 missing-header frames and the four E2328 sheet controls."""
import json
import lzma
from pathlib import Path
import sys

S,W,T=map(Path,sys.argv[1:])
q=json.loads((W/'proof.json').read_text())
selected={}
for r in q['rows']:
    for a in r['archive']:
        if a['verdict']=='noCheckedConfigMetadata' or r['h'].startswith('47b2b860'):
            selected[r['h'],a['frame'][0]]=a['frame']
assert len(selected)==48 and len({k[0] for k in selected})==5
rows=[f for f in json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames'] if (f['h'],f['offsets'][0]) in selected]
assert len(rows)==48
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
src=src.replace("x.frames.length,0),289","x.frames.length,0),48")
assert "x.frames.length,0),48" in src
assert src.count('out.push({h,keyword,rf:[...feature],frames:framesOut});')==1
src=src.replace('out.push({h,keyword,rf:[...feature],frames:framesOut});',"const h2=A.exact('Header2'),mh=A.exact('Config-0-ModelHeader');\n out.push({h,keyword,rf:[...feature],frames:framesOut,metadata:{\n  cmgrHdr2:!!A.exact('CMgrHdr2'),fullHeader2:!!(h2&&mh&&A.read(h2).equals(A.read(mh))),\n  localModelHeaderPresent:!!mh,globalHeaderPresent:!!h2},sharedHeader:h2?A.read(h2).toString('base64'):null});")
(T/'read.cjs').write_text(src)
