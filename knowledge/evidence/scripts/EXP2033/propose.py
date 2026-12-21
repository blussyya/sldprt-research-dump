from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

s,p,o=map(Path,sys.argv[1:])
d=Path(__file__).resolve().parent
def read(e,k):
    b=(s/f'EXP{e}'/k).read_bytes()
    return json.loads(lzma.decompress(b)if k.endswith('.xz')else b)
a=json.load(lzma.open(d/'original.json.xz'))
n=json.load(lzma.open(d/'net.json.xz'))
k=a['counts']
assert (k['typedLeft'],k['exactFence'],k['zeroAtFence'],k['nonzeroAtFence'])==(1549,1549,1454,95)
assert (n['counts']['typedLeft'],n['counts']['exactFence'],n['counts']['ambiguous'],n['counts']['nonzeroAtFence'])==(3350,3343,7,0)
scope=p.read_bytes()
assert sha256(scope).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
old={(h,i,x,y)for h,i,c,x,y,*_ in json.loads(scope)['rows']}
prior=defaultdict(list)
for e,f in ((1908,'delta.json.xz'),(1921,'delta.json'),(1934,'delta.json'),(1941,'delta.json'),(1946,'delta.json'),
            (1990,'delta.json'),(1991,'delta.json'),(1996,'delta.json'),(1998,'delta.json.xz'),(2004,'delta.json.xz'),
            (2008,'delta.json'),(2014,'delta.json'),(2021,'delta.json'),(2024,'delta.json')):
    for h,i,j,v in read(e,f):
        if j is None:prior[h,i].extend((x,y)for x,y,*_ in v)
result=defaultdict(list)
by=Counter();overlap=0
for h,i,c,x,z,digest,zero,typ in a['rows']:
    if z-x not in (4,8):continue
    by[z-x]+=1
    assert zero and (h,i,x,z)in old
    lo=z-4
    if any(not(y<=lo or z<=a) for a,y in prior[h[:8],i]):
        overlap+=1
        continue
    result[h[:8],i].append([lo,z,'topologyReference.precedingFourLiteralZerosUnknown',2033,'outside'])
assert by=={4:714,8:478}
rows=[[h,i,None,sorted(v)]for (h,i),v in sorted(result.items())]
for h,i,j,v in rows:
    assert all(a[1]<=b[0]for a,b in zip(v,v[1:]))
added=sum(y-x for *_,v in rows for x,y,*_ in v)
assert added+4*overlap==4768
prior0=read(2024,'counts.json')
data=(json.dumps(rows,separators=(',',':'))+'\n').encode()
o.write_bytes(data)
print(json.dumps(dict(newExtractedBytes=added,newExplicitUnknownBytes=added,previouslyCoveredRanges=overlap,
    remainingBytes=dict(expanded=683,extracted=prior0['remainingBytes']['extracted']-added),
    remainingResolvedFeatures=prior0['remainingResolvedFeatures']-added,remainingConfigN=prior0['remainingConfigN'],
    deltaSHA256=sha256(data).hexdigest()),separators=(',',':'),sort_keys=True))
