from collections import Counter
from pathlib import Path
import importlib.util,json,sys,lzma
from hashlib import sha256

p,D=map(Path,sys.argv[1:3]);p=p.resolve()
spec=importlib.util.spec_from_file_location('fixed_atlas',p/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert Path(m.__file__).resolve()==p/'EXP1702/coverage.py'
head=(p/'EXP2112/rank.py').read_text()
exec(head[head.index('later=('):head.index('for serial')])
later=(*later,2114,2115)
target=json.load(open(D/'original.json'))
assert target['counts']['fixedCandidates']==131 and target['counts']['pairCandidates']==81
A={(r['h'][:8],r['i']):[]for r in target['rows']}
N={};files=m.read(186,'atlas')
for H,i in A:
    [h]=[h for h in files if h.startswith(H)]
    info=files[h][4][i];assert info[0]=='Config-N'
    N[H,i]=info[1]
base={(h,i):rs for h,i,rs in m.read(186,'ledger') if (h,i) in A}
assert A.keys()==base.keys()
for exp in (*m.ATLAS_DELTAS,*later):
    for h,i,j,rs in new_delta(exp):
        if j is None and (h,i) in A:
            base[h,i]=m.merge(base[h,i],rs,N[h,i])
for r in target['rows']:
    key=(r['h'][:8],r['i'])
    a,z=r['a'],r['z']
    rr=base[key];[j]=[j for j,b in enumerate(rr)if b[:3]==[a,z,'outside']]
    assert rr[j-1][2]=='style.fontData' and rr[j+1][2]=='style.fontName'
    assert r['priorSameScope'] and not r['shifts']
    x,y=r['range']
    if r['kind']=='fixed':
        assert y==z and y-x==17
        widths=(4,4,8,1)
        labels=('fixedThreeU32Unknown','fixedMinusOneI32Unknown','fixedTwoZeroU32Unknown','fixedOneByteUnknown')
    else:
        assert x==a and y-x==12 and r['kind']=='pair'
        widths=(2,4,2,4)
        labels=('firstModeU16Unknown','firstMinusOneF32Unknown','secondModeU16Unknown','secondMinusOneF32Unknown')
    for w,k in zip(widths,labels,strict=True):
        A[key].append([x,x+w,'fontGapCopy.'+k,2120,'outside'])
        x+=w
    assert x==y
out=[];T=Counter()
for key,rs in sorted(A.items()):
    r=sorted(rs)
    assert all(a[1]<=b[0]for a,b in zip(r,r[1:]))
    m.merge(base[key],r,N[key])
    for a,z,k,*_ in r:T[k]+=z-a
    out.append([*key,None,r])
assert sum(T.values())==131*17+81*12==3199 and sum(len(a[-1])for a in out)==848
print(json.dumps(out,separators=(',',':')))
