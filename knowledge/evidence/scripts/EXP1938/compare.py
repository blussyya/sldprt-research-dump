"""Distinguish the earlier open-flag offsets from the later knot-type offsets."""
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p=Path(sys.argv[1])
def read(exp,name):
    d=p/f'EXP{exp}'
    checks={f:h for h,f in (s.split(maxsplit=1) for s in (d/'SHA256SUMS').read_text().splitlines())}
    b=(d/name).read_bytes()
    s=sha256(b).hexdigest()
    assert s==checks[name]
    return json.loads(lzma.decompress(b) if name.endswith('.xz') else b),s

roster=json.loads(lzma.decompress((p/'EXP1670/scope.json.xz').read_bytes()))
by={r['h'][:8]:r['h'] for r in roster}
assert len(by)==len({r['h'] for r in roster})
old,a=read(1787,'delta.json')
new,b=read(1933,'delta.json.xz')
def of(rows,types,exp):
    out={}
    for h,i,j,ls in rows:
        full=by[h[:8]]
        assert full.startswith(h)
        for start,end,label,e,was in ls:
            assert end==start+1 and e==exp and was=='plain'
            q=full,i,j,start
            assert q not in out
            out[q]=types[label]
    return out
closed=of(old,{'localNurbsSurface.uStoredOpenFlag':'u','localNurbsSurface.vStoredOpenFlag':'v'},1787)
knot=of(new,{'localNurbsSurface.uKnotTypeCode':'u','localNurbsSurface.vKnotTypeCode':'v'},1933)
assert len(closed)==1684 and len(knot)==1686 and not closed.keys()&knot.keys()
remain=[]
hits=set()
for (h,i,j,start),axis in sorted(knot.items()):
    q=h,i,j,start+11
    if q not in closed:remain.append([h,i,j,start,axis])
    else:
        assert closed[q]==axis
        hits.add(q)
assert hits==set(closed)
assert [(h[:8],i,j,x,a) for h,i,j,x,a in remain]==[('5f8e9db3',0,0,15627,'u'),('5f8e9db3',0,0,15628,'v')]
print(json.dumps(dict(openFlagBytes=1684,knotTypeBytes=1686,overlap=0,matchedElevenBytesLater=1684,
    nonMatchingKnotSlots=remain,sourceSHA256={'EXP1787/delta.json':a,'EXP1933/delta.json.xz':b}),
    separators=(',',':'),sort_keys=True))
