"""Check both new optional maps against the exact EXP1775 cumulative union."""
from hashlib import sha256
from pathlib import Path
import json
import sys

root=Path(sys.argv[1]).resolve()
companions,headmap=map(Path,sys.argv[33:35])
proof=Path(sys.argv[35])
assert len(sys.argv)==36
sys.argv=sys.argv[:33]
prior=(root/'EXP1775/extend.py').read_text()
marker="p=root/'EXP1696/project_residual.py'"
assert prior.count(marker)==1
addon="""
wrapped=union.Index
def final(name,proof_arg,offsets,base):
    if name not in ('companionPairs','splineHeads'):
        return wrapped(name,proof_arg,offsets,base)
    obj=_NewIndex()
    obj.name=name
    data=Path(offsets).read_bytes()
    if name=='companionPairs':
        expected=(root/'EXP1778/delta.sha256').read_text().strip()
        size=21352
        experiment=1778
    else:
        proof_data=json.loads(proof.read_bytes())
        expected=proof_data['deltaSHA256']
        size=proof_data['rangeBytes']
        experiment=1780
    assert sha256(data).hexdigest()==expected
    short={(h[:8],i,j):(h,i,j) for h,i,j in base}
    assert len(short)==len(base)==289
    items=json.loads(data);obj.spans={}
    for h,i,j,v in items:
        k=(h,i,j) if len(h)==64 else short[h,i,j]
        assert k in base and k not in obj.spans
        assert all(row[-2:]==[experiment,'plain'] for row in v)
        union.checks(v,base[k]['bytes'])
        obj.spans[k]=v
    assert sum(z-a for rs in obj.spans.values() for a,z,*_ in rs)==size
    return obj
class _NewIndex:
    def frame(self,k):
        return self.spans.get(k,[])
union.Index=final
opts.extend(('--index','companionPairs',str(root/'EXP1778'),str(companions)))
opts.extend(('--index','splineHeads',str(proof),str(headmap)))
"""
exec(compile(prior.replace(marker,addon+marker),str(root/'EXP1775/extend.py'),'exec'))
