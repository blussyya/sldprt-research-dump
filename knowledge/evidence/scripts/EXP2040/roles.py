from hashlib import sha256
from pathlib import Path
from collections import Counter,defaultdict
import json,lzma,sys

s,idx,o=map(Path,sys.argv[1:]);d=Path(__file__).resolve().parent
def read(exp,f):
    b=(s/f'EXP{exp}'/f).read_bytes()
    return json.loads(lzma.decompress(b) if f.endswith('.xz')else b)
or0=json.loads((d/'lw-original-final.json').read_bytes())
ne0=json.loads((d/'lw-net-final.json').read_bytes())
assert or0['counts']==dict(checked=14,lwAdmitted=14,nextName=14,sameLW=1,shiftLW=0)
assert ne0['counts']==dict(checked=83,lwAdmitted=83,nextName=73,sameLW=1,shiftLW=0)
q,=(r for r in or0['rows']if r[7])
assert q[0].startswith('3edbf014') and q[1:9]==[9,299449,299793,0,299565,595,[[822,-1]],0]
n,=(r for r in ne0['rows']if r[7])
assert n[0].startswith('a0438bdb') and n[1:9]==[25,41305,41613,0,41389,None,[[59,1]],0]
owned=json.loads((d/'owned-and-alternates-original.json').read_bytes())
assert len(owned)==14 and all(not t['facts'] and not any(t['shift']) for t in owned)
assert sum(t['other'] for t in owned)==136
bb=idx.read_bytes();assert sha256(bb).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
h,i,a,z,cfg,p,_,_,_,_=q
assert (h,i,a,z) in {(r[0],r[1],r[3],r[4])for r in json.loads(bb)['rows']}
prior=defaultdict(list)
for e,f in ((1908,'delta.json.xz'),(1921,'delta.json'),(1934,'delta.json'),(1941,'delta.json'),(1946,'delta.json'),
            (1990,'delta.json'),(1991,'delta.json'),(1996,'delta.json'),(1998,'delta.json.xz'),(2004,'delta.json.xz'),
            (2008,'delta.json'),(2014,'delta.json'),(2021,'delta.json'),(2024,'delta.json'),(2033,'delta.json.xz'),
            (2034,'delta.json.xz'),(2036,'delta.json'),(2038,'delta.json')):
    if e==2038 and not (s/f'EXP{e}'/f).exists():
        if (s/f'EXP{e}/delta.json.xz').exists():f='delta.json.xz'
        else:raise SystemExit('EXP2038 is a prerequisite for this ledger')
    for he,j,k,spans in read(e,f):
        if k is None:prior[he,j].extend((a,b)for a,b,*_ in spans)
assert all(hi<=p or p+48<=lo for lo,hi in prior[h[:8],i])
delta=[[h[:8],i,None,[[p,p+24,'copiedReferencePlane.poseOriginMetresLE64',2040,'outside'],
                    [p+24,p+48,'copiedReferencePlane.poseNegatedLiteralNormalLE64',2040,'outside']]]]
b=(json.dumps(delta,separators=(',',':'))+'\n').encode()
o.write_bytes(b)
prior36=read(2036,'counts.json')
prior38=(s/'EXP2038'/'delta.json').read_bytes()
assert sha256(prior38).hexdigest()=='a6205dccb9b11139187ec65b2d89fe828bfb8cd4364b3590a7e322bef142d44e'
n38=sum(hi-lo for *_,v in json.loads(prior38) for lo,hi,*_ in v)
assert n38==126
print(json.dumps(dict(newCheckedRoleBytes=48,newExtractedBytes=48,
    remainingBytes=dict(expanded=683,extracted=prior36['remainingBytes']['extracted']-n38-48),
    remainingResolvedFeatures=prior36['remainingResolvedFeatures']-n38-48,
    remainingConfigN=prior36['remainingConfigN'],deltaSHA256=sha256(b).hexdigest(),prior='EXP2038'),
    separators=(',',':'),sort_keys=True))
