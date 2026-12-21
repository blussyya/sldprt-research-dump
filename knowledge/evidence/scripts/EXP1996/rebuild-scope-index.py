from collections import defaultdict, Counter
from pathlib import Path
import importlib.util, json, sys
import numpy as np

p, output=map(Path,sys.argv[1:])
spec=importlib.util.spec_from_file_location('fixed_atlas',p/'EXP1702/coverage.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
streams = {}
for h,(code,_,_,_,parts) in m.read(186,'atlas').items():
    for i,(name,n,_) in enumerate(parts):
        if name=='Config-N-ResolvedFeatures':
            streams[h[:8],i]=(h,code,n)
base={(h,i):r for h,i,r in m.read(186,'ledger') if (h,i) in streams}
assert set(base)==set(streams)
patches=defaultdict(list)
for serial, n in enumerate(m.ATLAS_DELTAS):
    for h,i,j,r in m.checked(n,'delta'):
        if j is None and (h,i) in streams:
            patches[h,i].append(r)
    if (serial+1)%100==0:print('checked deltas:',serial+1,flush=True)
labels=['outside']; ids={'outside':0}
def assign(tag):
    if tag not in ids:
        ids[tag]=len(labels);labels.append(tag)
        assert len(labels)<65535
    return ids[tag]
groups=defaultdict(list); raw=[]
for key,(h,code,n) in sorted(streams.items()):
    i=key[1]
    b=np.full(n,65535,dtype=np.uint16)
    pos=0
    for a,z,k,*_ in base[key]:
        assert a==pos<z<=n
        b[a:z]=assign(k);pos=z
    assert pos==n
    for patch in patches[key]:
        e=0
        for a,z,k,exp,old in sorted(patch):
            assert e<=a<z<=n and (b[a:z]==assign(old)).all(), (key,a,z,old,exp)
            b[a:z]=assign(k);e=z
    mask=b==0
    z=np.flatnonzero(np.r_[False,mask,False][1:]!=np.r_[False,mask,False][:-1])
    for first,last in zip(z[::2],z[1::2]):
        a,b0=int(first),int(last)
        l='<start>' if a==0 else labels[int(b[a-1])]
        r='<end>' if b0==n else labels[int(b[b0])]
        record=[h,i,code,a,b0,l,r,n]
        raw.append(record);groups[l,r].append(record)
assert sum(r[4]-r[3] for r in raw)==3725338
out=[]
for (l,r), xs in groups.items():
    out.append((sum(y[4]-y[3] for y in xs),len(xs),l,r,Counter(y[4]-y[3] for y in xs).most_common(5),len({y[0] for y in xs}),sorted({y[2] for y in xs})))
output.write_text(json.dumps(dict(rows=raw,grouped=sorted(out,reverse=True)),separators=(',',':'))+'\n')
for item in sorted(out,reverse=True)[:32]:print(*item)
