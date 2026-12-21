from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s,idx,out=map(Path,sys.argv[1:])
d=Path(__file__).resolve().parent
o=json.loads((d/'original.json').read_bytes())
n=json.loads((d/'net.json').read_bytes())
assert o['counts']==dict(typedLeft=21,outerFence=21,nestedFence=21,fullCopies=21,earlierCopies=20,matches=585)
assert n['counts']==dict(typedLeft=3350,outerFence=7,nestedFence=5,fullCopies=0,earlierCopies=0,matches=0)
buf=idx.read_bytes()
assert sha256(buf).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
base={(h,i,x,z)for h,i,c,x,z,*_ in json.loads(buf)['rows']}
def read(k,f):
    b=(s/f'EXP{k}'/f).read_bytes()
    return json.loads(lzma.decompress(b)if f.endswith('.xz')else b)
prior=defaultdict(list)
for e,f in ((1908,'delta.json.xz'),(1921,'delta.json'),(1934,'delta.json'),(1941,'delta.json'),(1946,'delta.json'),
            (1990,'delta.json'),(1991,'delta.json'),(1996,'delta.json'),(1998,'delta.json.xz'),(2004,'delta.json.xz'),
            (2008,'delta.json'),(2014,'delta.json'),(2021,'delta.json'),(2024,'delta.json'),(2033,'delta.json.xz'),
            (2034,'delta.json.xz')):
    for h,i,j,v in read(e,f):
        if j is None:prior[h,i].extend((a,z)for a,z,*_ in v)
rows=defaultdict(list)
fields={0:'shortTagUnknown',2:'leadingWordsUnknown',10:'checkedVariant',14:'flagAndIdWordsUnknown',22:'doubleSentinel',38:'terminalZeroUnknown'}
offsets=[*fields,40]
for h,i,c,a,z,u,sha,k,t,tail,found,sp,tp in o['rows']:
    assert c==9000 and found and not any(sp+tp) and (h,i,a,z)in base
    assert z-a in (224,232) and u==a+4 and k==4 and t in (512,768)and tail==0
    assert all(y<=u or (u+40)<=x for x,y in prior[h[:8],i])
    rows[h[:8],i].extend([[u+x,u+y,'nestedRefHeader.'+fields[x],2036,'outside']for x,y in zip(offsets,offsets[1:])])
p=[[h,i,None,sorted(v)]for (h,i),v in sorted(rows.items())]
for h,i,j,v in p:assert all(a[1]<=b[0]for a,b in zip(v,v[1:]))
known=sum(z-a for *_,q in p for a,z,k,*_ in q if not k.endswith('Unknown'))
unknown=sum(z-a for *_,q in p for a,z,k,*_ in q if k.endswith('Unknown'))
assert known==unknown==420
b=(json.dumps(p,separators=(',',':'))+'\n').encode()
out.write_bytes(b)
pr=read(2034,'counts.json')
print(json.dumps(dict(newExtractedBytes=known+unknown,newCheckedRoleBytes=known,newExplicitUnknownBytes=unknown,
                      remainingBytes=dict(expanded=683,extracted=pr['remainingBytes']['extracted']-known-unknown),
                      remainingConfigN=pr['remainingConfigN'],remainingResolvedFeatures=pr['remainingResolvedFeatures']-known-unknown,
                      deltaSHA256=sha256(b).hexdigest()),sort_keys=True,separators=(',',':')))
