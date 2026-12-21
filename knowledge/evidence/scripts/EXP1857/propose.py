from collections import Counter
from hashlib import file_digest
import json,lzma,sys
with open(sys.argv[2],'rb') as f:
    assert file_digest(f,'sha256').hexdigest()==sys.argv[3]
with open(sys.argv[2]) as f:
    R={}
    for line in f:
        h,i,j,rows=json.loads(line)
        assert (h,i,j) not in R
        R[h,i,j]=rows
C=Counter()
out=[]
with lzma.open(sys.argv[1]) as f:
    src=json.load(f)
for row in src['frames']:
    k=tuple(row[x] for x in ('h','stream','frame'))
    old=R.pop(k)
    ranges=[]
    for n,field,a,z,_,role,shifts in row['head']:
        prefix='POINTER_LIS_BLOCK' if field in ('n_entries','next_block') else 'LIST'
        oldField=f'{prefix}.{field}'
        assert any(x<=a<z<=y and name==oldField for x,y,name,kind in old),(k,a,z,oldField)
        assert not any(x and y for _,x,y in shifts)
        label='localAttributeRoster.'+role
        C[oldField]+=z-a
        ranges.append([a,z,label,1857,'plain'])
    ranges.sort()
    assert all(x[1]<=y[0] for x,y in zip(ranges,ranges[1:]))
    out.append([*k,ranges])
assert not R and len(out)==289
print(json.dumps(out,separators=(',',':')))
print(json.dumps(C,sort_keys=True),file=sys.stderr)
