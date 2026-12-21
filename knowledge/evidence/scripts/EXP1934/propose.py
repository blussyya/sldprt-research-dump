from collections import defaultdict,Counter
from hashlib import sha256
import json,lzma,sys
from pathlib import Path
scope,p,evidence=map(Path,sys.argv[1:])
q={(h,c,i,a,z) for h,c,i,a,z in json.load(scope.open())['rows']}
assert len(q)==870 and sum(z-a for h,c,i,a,z in q)==36614
prior={1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
       1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567'}
for n,dig in prior.items():
    path=evidence/f'EXP{n}'/('delta.json.xz' if n==1908 else 'delta.json')
    raw=path.read_bytes()
    if n==1908: raw=lzma.decompress(raw)
    assert sha256(raw).hexdigest()==dig
    for key,i,j,spans in json.loads(raw):
        assert j is None
        for h,c,k,a,z in q:
            if h[:8]==key and i==k:assert all(y<=a or x>=z for x,y,*_ in spans)
out=defaultdict(list); by=Counter(); files=set();siblings=0
K={'moEndFaceSurfIdRep_c':'literalFaceName.twoWordEndFaceDeclaration',
   'moEndFace3IntSurfIdRep_c':'literalFaceName.threeWordEndFaceDeclaration',
   'moFromSktEnt3IntSurfIdRep_c':'literalFaceName.threeWordSketchSideDeclaration'}
r=json.load(p.open())
assert len(r)==29
for x in r:
    h,i,c,a,z,t,b=(x[k] for k in ('h','i','c','a','z','at','body'))
    assert (h,c,i,a,z) in q and a<=t<b<b+2==z
    v=x['native']
    matched={tuple(k[:2])for y in v['main'] for k in y[2]}
    if matched!={('face',x['expected'])} or any(v['shifts']):continue
    if x['priorTypes'][2]!=[x['expected']] or any(l for j,l in enumerate(x['priorTypes']) if j!=2):continue
    siblings+=any(y[1]['main'] for y in x['siblings'])
    by[x['name']]+=1;files.add(h)
    out[h[:8],i]+=[[t,b,K[x['name']],1934,'outside'],[b,z,'literalFaceName.contextNull',1934,'outside']]
R=[]
for (h,i),sp in sorted(out.items()):
    sp.sort()
    assert all(a[1]<=b[0] for a,b in zip(sp,sp[1:]))
    R.append([h,i,None,sp])
assert len(files)==12 and len(R)==21 and sum(by.values())==22 and siblings==11
assert sum(y-x for h,i,j,r in R for x,y,*_ in r)==692
print(json.dumps(R,separators=(',',':')))
print(json.dumps(dict(by=by,files=len(files),records=sum(by.values()),streams=len(R),siblingMatches=siblings),sort_keys=True),file=sys.stderr)
