from pathlib import Path
from collections import defaultdict,Counter
import json,lzma,sys
s,root=map(Path,sys.argv[1:])
raw={p.stem for p in root.glob('*.sldprt')};types={'moEndFaceSurfIdRep_c':40,'moEndFace3IntSurfIdRep_c':81,'moFromSktEnt3IntSurfIdRep_c':83}
with lzma.open(s/'EXP1149/net-literal-name-widths.json.xz','rt') as f:
    by=defaultdict(list)
    for r in json.load(f)['rows']:
        h=r['file'];c=r['code'];nm=r['className'];a=r['at'];z=r['body']+2
        if h in raw and nm in types and {x['nativeType'] for x in r['tests'][2]}=={types[nm]} and not any(x for i,x in enumerate(r['tests']) if i!=2):
            by[c,nm].append((h,c,r['stream'],a,z))
rows=sorted({x for arr in by.values() for x in sorted(arr)[:2]})
assert rows
print(json.dumps(dict(rows=rows),separators=(',',':')))
