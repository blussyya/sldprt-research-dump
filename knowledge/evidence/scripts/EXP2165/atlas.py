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
later=(*later,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150)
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
    assert rr[j-1][2]=='config.firstSize' and rr[j+1][2]=='appearance.declaration'
    C['outsideBytes']+=z-a
    C['exactGaps']+=1
assert C=={'outsideBytes':13174,'exactGaps':168} and 2120 in later


proof=json.load(lzma.open(sys.argv[3]))
original={(h,i,a,z):(r[-2],r[-1]) for r in proof['rows'] for h,i,c,a,z in (r[:5],)}
assert len(original)==168
patch=defaultdict(list)
for h,i,c,a,z,n in rows:
    f,r=original.pop((h,i,a,z))
    assert r is not None and f['checkedNodeName']==1
    x,y,p=r
    assert a+8==x<y==a+26<p and p+24==z
    assert not f.get('shiftedRoot') and not f.get('historyShiftedReleaseMatches')
    K=patch[h[:8],i]
    if f.get('releaseMatchesAnyHistory')==1:
        K.append([a+4,a+8,'configPartRoot.historyCorroboratedReleaseLE32',2165,'outside'])
    K.append([x,y,'configPartRoot.nodeNameClassDeclaration',2165,'outside'])
    K.append([y,p,'configPartRoot.archivedNameCString',2165,'outside'])
assert not original
result=[]; totals=Counter()
for key,rs in sorted(patch.items()):
    assert all(x[1]<=y[0]for x,y in zip(sorted(rs),sorted(rs)[1:]))
    m.merge(base[key],sorted(rs),A[key])
    result.append([*key,None,sorted(rs)])
    for a,z,k,*_ in rs:totals[k]+=z-a
assert sum(len(r[-1]) for r in result)==503
assert totals=={'configPartRoot.historyCorroboratedReleaseLE32':668,
                'configPartRoot.nodeNameClassDeclaration':3024,
                'configPartRoot.archivedNameCString':4774}
print(json.dumps(result,separators=(',',':')))
