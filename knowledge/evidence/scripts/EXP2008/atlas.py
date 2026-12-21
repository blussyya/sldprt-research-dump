from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import importlib.util,json,lzma,sys
import numpy as np
s,decoded,out=map(Path,sys.argv[1:])
p=(s/'EXP1702/coverage.py').resolve()
spec=importlib.util.spec_from_file_location('fixed_atlas',p)
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert Path(m.__file__).resolve()==p
rows=json.loads(decoded.read_bytes())['rows']
files={}
P=defaultdict(list)
for h,i,c,a,z,n,end,_,short,long,*_ in rows:
    assert (end-a,short,long)==(2*short,n-1,0)
    key=h[:8],i
    P[key].append([a,end,'guidPrecedingArchiveList.shortReferences',2008,'outside'])
    files[key]=(h,c)
shape={}
for h,(code,_,_,_,parts) in m.read(186,'atlas').items():
    for i,(name,n,_) in enumerate(parts):
        if (h[:8],i) in files:
            assert name=='Config-N-ResolvedFeatures' and files[h[:8],i]==(h,code)
            shape[h[:8],i]=n
assert shape.keys()==P.keys()
L={}
def label(name):
    return L.setdefault(name,len(L))
outside=label('outside')
A={}
for h,i,intervals in m.read(186,'ledger'):
    k=h,i
    if k not in shape:continue
    b=np.ndarray(shape[k],dtype=np.uint16)
    pos=0
    for a,z,name,*_ in intervals:
        assert a==pos<z<=len(b)
        b[a:z]=label(name)
        pos=z
    assert pos==len(b)
    A[k]=b
assert A.keys()==P.keys()
def apply(rows):
    for h,i,j,spans in rows:
        k=h,i
        if j is not None or k not in A:continue
        b=A[k];end=0
        for a,z,name,exp,old in sorted(spans):
            assert end<=a<z<=len(b) and (b[a:z]==label(old)).all(),(k,a,z,exp,old)
            b[a:z]=label(name)
            end=z
for n in m.ATLAS_DELTAS:
    apply(m.checked(n,'delta'))
sources={}
def read(n,name):
    d=s/f'EXP{n}'
    b=(d/name).read_bytes()
    H={f:h for h,f in (r.split(maxsplit=1) for r in (d/'SHA256SUMS').read_text().splitlines())}
    digest=sha256(b).hexdigest()
    assert H[name]==digest,(n,name)
    sources[f'EXP{n}/{name}']=digest
    return json.loads(lzma.decompress(b) if name.endswith('.xz') else b)
for n in (1908,1921,1934,1941,1946,1990,1991,1996,1998):
    apply(read(n,'delta.json.xz' if n in (1908,1998) else 'delta.json'))
base=read(2000,'counts.json')
apply(read(2004,'delta.json.xz'))
base=read(2004,'counts.json')
for h,i,c,a,z,*_ in rows:
    b=A[h[:8],i]
    assert b[a-1]==label("topologyReference.zeroWordUnknown")
    assert (b[z:z+76]==label("historicalPartitionFace.nativeOwnerGuidCString")).all()
delta=[[h,i,None,sorted(v)]for (h,i),v in sorted(P.items())]
assert len(rows)==26 and sum(z-a for _,_,_,v in delta for a,z,*_ in v)==642
apply(delta)
out.write_text(json.dumps(delta,separators=(',',':'))+'\n')
print(json.dumps(dict(prior=sources,spans=26,bytes=642,remainingResolvedFeatures=base['remainingResolvedFeatures']-642,
    remainingBytes=dict(extracted=base['remainingBytes']['extracted']-642,expanded=base['remainingBytes']['expanded'])),
    sort_keys=True,separators=(',',':')))
