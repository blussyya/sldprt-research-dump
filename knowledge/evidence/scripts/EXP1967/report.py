"""Summarize type-12 neighbor fields without substituting ordinary namespace indexes."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

mode, pp, scripts = sys.argv[1:]
p=Path(scripts)
d=json.loads(lzma.decompress(Path(pp).read_bytes()))
L={}
fields={'BODY.next','BODY.previous'}
if mode=='original':
    residual=lzma.decompress((p/'EXP1933/residual.ndjson.xz').read_bytes())
    assert sha256(residual).hexdigest()=='676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64'
    for h,i,j,r in map(json.loads,residual.splitlines()):
        assert (h,i,j) not in L
        L[h,i,j]={(a,z,k) for a,z,k,t in r if k in fields and t=='p'}
    assert len(L)==len(d)==289
    assert Counter(k for r in L.values() for a,z,k in r)=={'BODY.next':284,'BODY.previous':272}
    for n,name,digest in (
        (1871,'delta.json',None),
        (1955,'delta.json','f47e64a8d5b4f6ce305c20aaa4762d8c1bbc1408cd8789b62cd5cc78dfffc5e0'),
        (1957,'delta.json.xz','c627011061354078fe555dc6b60d8be221301055c927e6faeaa4c2a9aca822ef'),
        (1961,'delta.json','df66685e5c57ca6baa3de434c1da6994266d16b5aedbb20dca2c74d769823901')):
        b=(p/f'EXP{n}'/name).read_bytes()
        if name.endswith('.xz'):b=lzma.decompress(b)
        if digest:assert sha256(b).hexdigest()==digest
        old={(h[:8],i,j):r for h,i,j,r in json.loads(b)}
        for (h,i,j),r in L.items():
            assert all(z<=lo or hi<=a for a,z,k in r for lo,hi,*_ in old.get((h[:8],i,j),[]))
counter=Counter(); patterns=Counter(); world=Counter(); source=Counter(); unmatched=Counter(); seen={}
for f in d:
    key=f['h'],f['stream'],f['frame']
    if mode=='original':
        expected=L.pop(key).copy()
        assert len(f['bodies'])==1 and not f['worldLists']
        if 'otherNamespace' in f:
            t=f['h'],f['config']
            if t in seen:assert seen[t]==f['otherNamespace']
            seen[t]=f['otherNamespace']
    for worldID,head,status,chain,owned,covered in f['worldLists']:
        world[status]+=1
        world['checked complete owners']+=covered
        world['full '+str(len(chain))]+=covered
        world['zero head']+=head==0
    for index,parent,parentType,nxt,prev in f['bodies']:
        counter['BODY records']+=1
        counter['BODY parent type '+str(parentType)]+=1
        patterns[(nxt[3] if nxt else 'absent',prev[3] if prev else 'absent')]+=1
        for tail,slot in [('next',nxt),('previous',prev)]:
            if slot is None:
                counter[tail+' absent']+=1
                continue
            a,z,target,cls,targetType,back,shift=slot
            counter[tail+' '+cls]+=1
            counter[tail+' width '+str(z-a)]+=1
            counter['shift-tested']+=len(shift)
            counter['raw shifted']+=sum(x for x,y in shift)
            assert not any(y for x,y in shift)
            if mode=='original' and (a,z,'BODY.'+tail) in expected:
                expected.remove((a,z,'BODY.'+tail))
                assert cls=='unresolved' and target in (4,5,6) and z-a==2
                unmatched[tail+':'+str(target)]+=1
                o=f.get('otherNamespace')
                if o:
                    T=dict(o['legacyTypes'])
                    source[tail+':'+str(T.get(target))+':'+o['state']]+=1
    if mode=='original':assert not expected
assert not L
result=dict(parts=len({f['h'] for f in d}),codes=sorted({f['code'] for f in d}),frames=len(d),counts=counter,
            patterns=sorted([list(a)+[c] for a,c in patterns.items()]),world=world,unmatched=unmatched,
            otherNamespace=source,otherNamespaceScopes=Counter(n['state'] for n in seen.values()))
print(json.dumps(result,sort_keys=True,separators=(',',':')))
