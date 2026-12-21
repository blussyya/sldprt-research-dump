"""Apply only the six exact typed box-copy intervals, split by their field roles."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, sys

prior, census, src = map(Path, sys.argv[1:])
baseline = json.loads(prior.read_bytes())
assert baseline['remainingBytes']['extracted']==6692645
assert baseline['remainingResolvedFeatures']==3725338
raw=census.read_bytes()
assert sha256(raw).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
rows=json.loads(raw)['rows']
assert sum(b-a for _,_,_,a,b,*_ in rows)==baseline['remainingResolvedFeatures']
scope={}
for h,i,c,a,b,left,right,n in rows:
    if (left,right)!=('checkedCopiedName.nativeWord7','parameterRelease.savedRelease'):continue
    assert c and 0<=a<b<=n
    scope.setdefault((h[:8],i),[]).append((a,b))
assert sum(len(x) for x in scope.values())==122
assert sum(b-a for x in scope.values() for a,b in x)==41044
delta=src.read_bytes()
Added=Counter()
cases=[]
for h,i,j,spans in json.loads(delta):
    assert j is None and len(h)==8
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    for k in range(0,len(spans),2):
        p,q=spans[k:k+2]
        a,m,label,n,old=p
        b,z,typ,code,c0=q
        assert 0<=a<m==b<z and m-a==24 and z-b==8
        assert n==code==1908 and old==c0=='outside'
        assert label=='releaseBox.literalCentreCopyMetresLE64' and typ=='releaseBox.literalDiagonalCopyMetresLE64'
        [bounded]=[(x,y) for x,y in scope[h,i] if x<=a<z<=y]
        Added[label]+=m-a
        Added[typ]+=z-b
        cases.append([h,i,a,z,*bounded])
assert len(cases)==6 and len({tuple(x[:4]) for x in cases})==6 and sum(Added.values())==192
new=dict(baseline)
new['remainingBytes']=dict(baseline['remainingBytes'])
new['remainingBytes']['extracted']-=192
new['remainingResolvedFeatures']-=192
new['deltaSHA256']=sha256(delta).hexdigest()
new['sourceExperiment']=1702
new['addedLiteralBoxCopyBytes']=Added
new['boundedCopyIntervals']=cases
print(json.dumps(new,sort_keys=True,separators=(',',':')))
