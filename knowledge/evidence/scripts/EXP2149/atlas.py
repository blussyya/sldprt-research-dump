from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import importlib.util,json,lzma,sys

p=Path(sys.argv[1]).resolve()
spec=importlib.util.spec_from_file_location('fixed_atlas',p/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert Path(m.__file__).resolve()==p/'EXP1702/coverage.py'
head=(p/'EXP2112/rank.py').read_text()
exec(head[head.index('later=('):head.index('for serial')])
later=(*later,2114,2115,2120,2122,2128,2133,2143,2144)
rows=[r[:5]+r[7:8] for r in json.load(lzma.open(sys.argv[2]))['rows']]
A={(h[:8],i):n for h,i,c,a,z,n,*_ in rows}
base={(h,i):rs for h,i,rs in m.read(186,'ledger') if (h,i) in A}
assert A.keys()==base.keys()
for exp in (*m.ATLAS_DELTAS,*later):
    for h,i,j,rs in new_delta(exp):
        if j is None and (h,i) in A:base[h,i]=m.merge(base[h,i],rs,A[h,i])
C=Counter()
for h,i,c,a,z,n,*_ in rows:
    rr=base[h[:8],i]
    [j]=[j for j,b in enumerate(rr) if b[:3]==[a,z,'outside']]
    assert rr[j-1][2]=='lightCopy.prefixWordsUnknown' and rr[j+1][2]=='feature.name'
    C['outsideBytes']+=z-a
    C['exactGaps']+=1
assert C=={'outsideBytes':26886,'exactGaps':295} and 2120 in later

proof=json.load(lzma.open(sys.argv[3]))
original={(h,i,a,z):(r[-2],r[-1]) for r in proof['rows'] for h,i,c,a,z in (r[:5],)}
assert len(original)==295
patch=defaultdict(list)
for h,i,c,a,z,n in rows:
    f,r=original.pop((h,i,a,z))
    if r is None:continue
    x,y,end,q,kind,ordinal=r
    assert x==a<y<end<q==z and f.get('exactGapRole')==1
    assert not any(f.get(k)for k in ('shiftedLightName','shiftedEnvironmentCount','perturbedEnvironmentCount'))
    patch[h[:8],i].append([a,y,'configLightTail.countedArchivedNameCString',2149,'outside'])
    if f.get('nextLiteral'):
        patch[h[:8],i].append([end,z,'configLightTail.nextDirectionalClassDeclaration',2149,'outside'])
assert not original
result=[]
for key,rs in sorted(patch.items()):
    assert all(x[1]<=y[0]for x,y in zip(sorted(rs),sorted(rs)[1:]))
    m.merge(base[key],sorted(rs),A[key])
    result.append([*key,None,sorted(rs)])
assert sum(len(r[-1]) for r in result)==383
totals=Counter()
for row in result:
    for a,z,k,*_ in row[-1]:totals[k]+=z-a
assert totals=={'configLightTail.countedArchivedNameCString':6960,'configLightTail.nextDirectionalClassDeclaration':2376}
print(json.dumps(result,separators=(',',':')))
