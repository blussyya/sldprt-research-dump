from collections import defaultdict,Counter
from pathlib import Path
import importlib.util,json,sys,lzma
from hashlib import sha256

p,D=map(Path,sys.argv[1:3])
p=p.resolve()
spec=importlib.util.spec_from_file_location('fixed_atlas',p/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert Path(m.__file__).resolve()==p/'EXP1702/coverage.py'
head=(p/'EXP2112/rank.py').read_text()
start=head.index('later=(');stop=head.index('for serial',start)
exec(head[start:stop])
target=json.load(open(D/'drafting-original.json'))
assert target['counts']['exactLists']==67 and target['counts']['provedBytes']==7884
A={(r['h'][:8],r['i']):[]for r in target['rows']}
N={}; files=m.read(186,'atlas')
for H,i in A:
    [h]=[h for h in files if h.startswith(H)]
    info=files[h][4][i]; assert info[0]=='Config-N'
    N[H,i]=info[1]
base={(h,i):rs for h,i,rs in m.read(186,'ledger') if (h,i) in A}
assert A.keys()==base.keys()
for exp in (*m.ATLAS_DELTAS,*later):
    for h,i,j,rs in new_delta(exp):
        if j is None and (h,i) in A:
            base[h,i]=m.merge(base[h,i],rs,N[h,i])
for r in target['rows']:
    key=(r['h'][:8],r['i'])
    a,z,p0=r['a'],r['z'],r['countAt']
    assert p0==a+204
    rr=base[key]
    [j]=[j for j,c in enumerate(rr)if c[:3]==[a,z,'outside']]
    assert rr[j-1][2]=='draftingExclusionList.unitCString' and rr[j+1][2]=='style.fontName'
    p1=p0+2
    assert r['count']==5 and len(r['strings'])==5 and not any(r['countShifts']+r['countChanges'])
    A[key].append([p0,p1,'draftingTail.countedStringCountLE16',2115,'outside'])
    for x,y in r['strings']:
        assert x==p1 and x<y<=z
        A[key].append([x,y,'draftingTail.countedUnicodeString',2115,'outside'])
        p1=y
    assert p1==z
out=[]
T=Counter()
for key,rs in sorted(A.items()):
    r=sorted(rs)
    assert all(a[1]<=b[0]for a,b in zip(r,r[1:]))
    m.merge(base[key],r,N[key])
    for a,z,k,*_ in r:T[k]+=z-a
    out.append([*key,None,r])
assert T=={'draftingTail.countedStringCountLE16':134,'draftingTail.countedUnicodeString':7750}
print(json.dumps(out,separators=(',',':')))
