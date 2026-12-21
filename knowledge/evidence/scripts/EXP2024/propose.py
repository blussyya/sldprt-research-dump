from collections import defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

S, prior, out = map(Path, sys.argv[1:])
D = Path(__file__).parent
read = lambda p: json.loads(p.read_bytes())
scope = read(D / 'scan-original.json')['rows']
assert read(D / 'scan-original.json')['counts'] == dict(parts=217, missingHistory=0, rfStreams=254,
                                                       fences=3, decls=3, displacedFences=0)
assert read(D / 'scan-net.json')['counts'] == dict(parts=1000, missingHistory=0, rfStreams=961,
                                                  fences=1, decls=4, displacedFences=0)
assert sha256(prior.read_bytes()).hexdigest() == 'e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
index = defaultdict(list)
for h,i,c,a,z,*_ in read(prior)['rows']:
    index[h,i].append((a,z))
other = defaultdict(list)
for n,f in ((1908,'delta.json.xz'), (1921,'delta.json'), (1934,'delta.json'), (1941,'delta.json'),
            (1946,'delta.json'), (1990,'delta.json'), (1991,'delta.json'), (1996,'delta.json'),
            (1998,'delta.json.xz'), (2004,'delta.json.xz'), (2008,'delta.json'), (2014,'delta.json'),
            (2021,'delta.json')):
    b=(S/f'EXP{n}'/f).read_bytes()
    if f.endswith('.xz'): b = lzma.decompress(b)
    for h,i,j,spans in json.loads(b):
        if j is None: other[h,i].extend((a,z)for a,z,*_ in spans)
keep = []
for h,c,cfg,i,a,_,fence,_ in scope:
    assert fence and cfg == 0
    possible = [(x,z)for x,z in index[h,i] if x <= a and a+24 <= z]
    if not possible:
        assert h.startswith('543861c9')
        continue
    assert len(possible)==1 and all(z<=a or a+24<=x for x,z in other[h[:8],i])
    keep.append([h[:8],i,None,[[a,a+24,'faceRadiusObject.literalDeclaration',2024,'outside']]])
assert [(h,v[0][:2])for h,i,j,v in keep] == [('0739c559',[242635,242659]),('e8c40c25',[307948,307972])]
previous = read(S/'EXP2021/counts.json')
assert previous['remainingBytes']==dict(expanded=683, extracted=6664927)
out.write_text(json.dumps(keep,separators=(',',':'))+'\n')
print(json.dumps(dict(newExtractedBytes=48, remainingBytes=dict(expanded=683,extracted=6664879),
                      remainingResolvedFeatures=3702704, remainingConfigN=814197,
                      deltaSHA256=sha256(out.read_bytes()).hexdigest()),sort_keys=True,separators=(',',':')))
