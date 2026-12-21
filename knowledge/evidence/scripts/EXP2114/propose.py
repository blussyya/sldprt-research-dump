"""Check the literal declarations and the independently typed complete component copy against the prior range ledger."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S,I,D=map(Path,sys.argv[1:])
src=I.read_bytes()
assert sha256(src).hexdigest()=='5880740b98bdd5e48624112111a5420f09ef8ba8ec93889fef63fa8e273c2121'
rank=json.loads(src)['rows']
base=[r[:8] for r in rank if r[5:7]==['copiedNamingLink.savedSecond','feature.name'] and r[-1]=='Config-N-ResolvedFeatures']
assert base==json.load(open(D/'feature-scope.json'))['rows']
release=[r[:8] for r in rank if r[5:7]==['copiedNamingLink.savedSecond','parameterRelease.savedRelease'] and r[-1]=='Config-N-ResolvedFeatures']
assert release==json.load(open(D/'scope.json'))['rows']
prev=json.load(open(S/'EXP1930/scope.json'))['rows']
assert {tuple([r[0],r[2],r[1],*r[3:5]])for r in release}=={tuple(r)for r in prev}
assert len(release)==114 and sum(r[4]-r[3]for r in release)==40001
assert len(base)==202 and sum(r[4]-r[3]for r in base)==39815
rows=json.load(open(D/'original.json'))['rows']
recent=defaultdict(list)
for n in range(1990,2114):
    opts=[]
    for name in ('delta.json','delta.json.xz'):
        f=S/f'EXP{n}'/name
        if f.exists():
            p=f.read_bytes()
            opts.append(json.loads(lzma.decompress(p) if f.suffix=='.xz' else p))
    if opts:
        assert all(e==opts[0] for e in opts)
        for h,i,j,*v in opts[0]:
            if j is None:
                assert len(v)==1
                recent[h[:8],i].extend((x,y)for x,y,*_ in v[0])
native={r['at']:r for r in json.loads((D/'native.json').read_bytes())}
out=[]
for r in rows:
    h,i,c,a,z,p,q=(r[k] for k in ('h','i','c','a','z','p','q'))
    assert (h,i,c,a,z) in {(h,i,c,a,z) for h,i,c,a,z,*_ in base}
    n=native[p]
    assert n['h']==h and n['i']==i and n['code']==c
    assert q-p==22 and len(r['children'])==(1 if c==16000 else 3)
    fields=[[p,q,'projectedLine.literalClass',2114,'outside']]
    if c==16000:
        w,x,all0,own,keys,shift=r['children'][0]
        assert x-w==79 and len(all0)==len(own)==keys==1 and all0==own and own[0][-1]=='moCompFace_c'
        assert not any(shift)
        assert n['summary']['targetFaceScopeStates']==10 and n['summary']['competingFaceStates']==10
        fields.append([w,x,'projectedLine.typedFaceComponentBodyCopy',2114,'outside'])
    else:
        assert c==8000 and all(rec[-2]==2 for rec in r['children'])
    assert all(v<=x or y<=u for x,y,*_ in fields for u,v in recent[h[:8],i])
    out.append([h[:8],i,None,fields])
assert len(out)==2 and sum(z-a for *_,rr in out for a,z,*_ in rr)==123
print(json.dumps(sorted(out),separators=(',',':')))
