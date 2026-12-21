from collections import defaultdict, Counter
from pathlib import Path
import importlib.util, json, sys, lzma
from hashlib import sha256
import numpy as np

p=Path(sys.argv[1])
spec=importlib.util.spec_from_file_location('fixed_atlas',p/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
streams = {}
for h,(code,_,_,_,parts) in m.read(186,'atlas').items():
    for i,(name,n,_) in enumerate(parts):
        if name in ('Config-N-ResolvedFeatures','Config-N'):
            streams[h[:8],i]=(h,code,n,name)
base={(h,i):r for h,i,r in m.read(186,'ledger') if (h,i) in streams}
assert set(base)==set(streams)
patches=defaultdict(list)
later=(1908,1921,1934,1941,1946,1990,1991,1996,1998,2004,2008,2014,2021,2024,
       2033,2034,2036,2038,2040,2042,2044,2051,2057,2068,2075,2076,2077,2083,2093)
def new_delta(n):
    D=p/f'EXP{n}'
    files=[D/k for k in ('delta.json','delta.json.xz') if (D/k).is_file()]
    if n in m.ATLAS_DELTAS:
        return m.checked(n,'delta')
    sides=[]
    sums={k.strip(): h for h,k in (line.split(maxsplit=1) for line in (D/'SHA256SUMS').read_text().splitlines())}
    for f in files:
        b=f.read_bytes()
        assert sha256(b).hexdigest()==sums[f.name],f
        sides.append(json.loads(lzma.decompress(b) if f.suffix=='.xz' else b))
    assert len(sides) in (1,2) and all(a==sides[0] for a in sides)
    return sides[0]
for serial, n in enumerate((*m.ATLAS_DELTAS,*later)):
    for h,i,j,r in new_delta(n):
        if j is None and (h,i) in streams:
            patches[h,i].append((n,r))

labels=['outside']; ids={'outside':0}
def assign(tag):
    if tag not in ids:
        ids[tag]=len(labels);labels.append(tag)
        assert len(labels)<65535
    return ids[tag]
groups=defaultdict(list); raw=[]
for key,(h,code,n,role) in sorted(streams.items()):
    i=key[1]
    b=np.full(n,65535,dtype=np.uint16)
    pos=0
    for a,z,k,*_ in base[key]:
        assert a==pos<z<=n
        b[a:z]=assign(k);pos=z
    assert pos==n
    for rev, patch in patches[key]:
        e=0
        for a,z,k,exp,old in sorted(patch):
            assert e<=a<z<=n and (b[a:z]==assign(old)).all(), (key,a,z,old,exp,rev,Counter(labels[k] for k in b[a:z]))
            b[a:z]=assign(k);e=z
    mask=b==0
    z=np.flatnonzero(np.r_[False,mask,False][1:]!=np.r_[False,mask,False][:-1])
    for first,last in zip(z[::2],z[1::2]):
        a,b0=int(first),int(last)
        l='<start>' if a==0 else labels[int(b[a-1])]
        r='<end>' if b0==n else labels[int(b[b0])]
        record=[h,i,code,a,b0,l,r,n,role]
        raw.append(record);groups[role,l,r].append(record)
totals=Counter({role:sum(r[4]-r[3] for r in raw if r[-1]==role) for role in {'Config-N-ResolvedFeatures','Config-N'}})
assert totals=={'Config-N-ResolvedFeatures':3694564,'Config-N':813584},totals
out=[]
for (role,l,r), xs in groups.items():
    out.append((sum(y[4]-y[3] for y in xs),len(xs),role,l,r,Counter(y[4]-y[3] for y in xs).most_common(5),len({y[0] for y in xs}),sorted({y[2] for y in xs})))
roles=sorted(set(totals))
out.sort(reverse=True)
summary=dict(through=2093,byRole={
  role:dict(outsideBytes=totals[role],streams=sum(r[3]==role for r in streams.values()),
            outsideWindows=sum(x[-1]==role for x in raw),
            outsideFamilies=sum(row[2]==role for row in out),
            topFamilies=[row for row in out if row[2]==role][:12])
  for role in roles}, deltaRevisions=len(m.ATLAS_DELTAS)+len(later))
print(json.dumps(summary,sort_keys=True,separators=(',',':')))
