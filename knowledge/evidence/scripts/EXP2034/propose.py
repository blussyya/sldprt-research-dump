from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

s,idx,o=map(Path,sys.argv[1:])
d=Path(__file__).resolve().parent
a=json.loads((d/'original-pairs.json').read_bytes())
n=json.loads((d/'net-pairs.json').read_bytes())
v=json.loads((d/'owned-original.json').read_bytes())
assert n==dict(counts=dict(typedLeft=3350),rows=[])
assert set(a['counts'].values())=={26} and len(a['rows'])==26 and len(v)==26
assert sum(q['states']for q in v)==270 and sum(q['sameBodyDistinctFace']for q in v)==140
assert len({q['cfg']for q in v})==23 and sum(q['wrongOwner']for q in v)==126
assert all(q['own']==1 and q['sameBodyDistinctFace']>0 and not any(q['shift'])for q in v)
for q in v:
    assert len(q['facts'])==q['sameBodyDistinctFace']
    for _,_,(m,n)in q['facts']:
        assert len(m)==len(n)==1 and m[0][:2]==n[0][:2]==['face',72] and m[0][4]==n[0][4]==2
        assert m[0][3]!=n[0][3]

ind = d/'independent'
assert (ind/'pairs.json').read_bytes()==(d/'original-pairs.json').read_bytes()
e=json.loads((ind/'registry-proof.json').read_bytes())
refs={(h,i,a): (c,start,tag,fr,doc)for h,i,c,a,start,tag,fr,doc,_ in e['raw']['rows']}
anchors={(q[0],q[1]):q for q in e['allocationAnchors']['anchors']}
assert len(refs)==26 and len(anchors)==23 and not e['allocationAnchors']['rows']
for q in v:
    h,i,a=q['h'],q['i'],q['a']
    c,start,tag,fr,doc=refs[h,i,a]
    anchor=anchors[h,i]
    assert c==9000 and anchor[3]<a and (fr,doc)==(anchor[5],anchor[6])
    assert tag==fr+756 and (fr&0x7fff)+2==doc and doc>=start
op=json.loads((ind/'incidence-proof.json').read_bytes())
assert len(op)==26 and sum(p['fullStates']for p in op)==140
for q in op:
    assert (q['h'],q['i'],q['a'])in refs
    for _,_,p,r,shared in q['pairs']:
        assert p['body']==r['body']==2 and p['node']!=r['node'] and not shared
        assert not set(p['edges']).intersection(r['edges'])

b=idx.read_bytes()
assert sha256(b).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
old={(h,i,x,y)for h,i,c,x,y,*_ in json.loads(b)['rows']}
def read(e,k):
    v=(s/f'EXP{e}'/k).read_bytes()
    return json.loads(lzma.decompress(v)if k.endswith('.xz')else v)
prior=defaultdict(list)
for e,f in ((1908,'delta.json.xz'),(1921,'delta.json'),(1934,'delta.json'),(1941,'delta.json'),(1946,'delta.json'),
            (1990,'delta.json'),(1991,'delta.json'),(1996,'delta.json'),(1998,'delta.json.xz'),(2004,'delta.json.xz'),
            (2008,'delta.json'),(2014,'delta.json'),(2021,'delta.json'),(2024,'delta.json'),(2033,'delta.json.xz')):
    for h,i,j,vals in read(e,f):
        if j is None:prior[h,i].extend((x,y)for x,y,*_ in vals)
r=defaultdict(list);span=lambda a,z,tag: [a,z,'pairedType72.'+tag,2034,'outside']
for q in v:
    h,i,a,z=q['h'],q['i'],q['a'],q['z']
    assert (h,i,a,z)in old and z-a==44 and all(y<=a or z<=x for x,y in prior[h[:8],i])
    for p in (a,a+20):
        r[h[:8],i].extend([span(p,p+4,'classAndContextUnknown'), span(p+4,p+6,'checkedFRClassRefLE16'),
           span(p+6,p+8,'checkedDocumentRefLE16'), span(p+8,p+12,'checkedFeatureLE32'),
           span(p+12,p+16,'checkedSavedSecondLE32'),span(p+16,p+20,'checkedNativeNameWordLE32')])
    r[h[:8],i].append(span(z-4,z,'trailingFourLiteralZerosUnknown'))
rows=[[h,i,None,sorted(v)]for (h,i),v in sorted(r.items())]
for h,i,j,v in rows:assert all(a[1]<=b[0]for a,b in zip(v,v[1:]))
hs=sum(z-a for *_,v in rows for a,z,*_ in v)
unknown=sum(z-a for *_,v in rows for a,z,l,*_ in v if l.endswith('Unknown'))
assert hs==1144 and unknown==312
b=(json.dumps(rows,separators=(',',':'))+'\n').encode()
o.write_bytes(b)
pr=read(2033,'counts.json')
print(json.dumps(dict(newExtractedBytes=hs,newExplicitUnknownBytes=unknown,newCheckedRoleBytes=hs-unknown,
    remainingBytes=dict(expanded=683,extracted=pr['remainingBytes']['extracted']-hs),
    remainingResolvedFeatures=pr['remainingResolvedFeatures']-hs,remainingConfigN=pr['remainingConfigN'],
    deltaSHA256=sha256(b).hexdigest()),sort_keys=True,separators=(',',':')))
