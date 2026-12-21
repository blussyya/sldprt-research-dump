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
later=(*later,2114,2115,2120,2122,2128,2133)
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
    assert rr[j-1][2]=='equation.managerCount' and rr[j+1][2]=='draftingExclusionList.prefixWordsUnknown'
    C['outsideBytes']+=z-a
    C['exactGaps']+=1
assert C=={'outsideBytes':48954,'exactGaps':162} and 2120 in later
if len(sys.argv)>3:
    proof=json.load(lzma.open(sys.argv[3]))
    original={(h,i,a,z):r[-1] for r in proof['rows'] for h,i,c,a,z in (r[:5],)}
    assert len(original)==162
    patch=defaultdict(list)
    for h,i,c,a,z,n in rows:
        field=original.pop((h,i,a,z))
        if field is None:continue
        x,y,word,text,named=field
        assert a<x<y<z and x-a in (28,30,38) and not named
        assert bool(y-x>4)==text
        patch[h[:8],i].append([x,y,'draftingStandard.framedNameCString',2144,'outside'])
    assert not original
    result=[]
    for key,rs in sorted(patch.items()):
        assert all(x[1]<=y[0] for x,y in zip(sorted(rs),sorted(rs)[1:]))
        m.merge(base[key],sorted(rs),A[key])
        result.append([*key,None,sorted(rs)])
    assert sum(len(r[-1]) for r in result)==149
    assert sum(y-x for r in result for x,y,*_ in r[-1])==880
    print(json.dumps(result,separators=(',',':')))
else:
    print(json.dumps(C,sort_keys=True,separators=(',',':')))
