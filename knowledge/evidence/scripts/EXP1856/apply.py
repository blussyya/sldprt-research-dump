"""Apply only the three independently proved optional range groups."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

p,out=map(Path,sys.argv[1:])
def load(path):
    raw=path.read_bytes()
    return lzma.decompress(raw) if path.suffix=='.xz' else raw
def named(n,path):
    folder=p/f'EXP{n}'
    b=(folder/path).read_bytes()
    declared={name:d for d,name in (line.split(maxsplit=1) for line in (folder/'SHA256SUMS').read_text().splitlines())}
    assert sha256(b).hexdigest()==declared[path]
    return lzma.decompress(b) if path.endswith('.xz') else b
raw=named(1855,'residual.ndjson.xz')
old=json.loads(named(1855,'summary.json'))
assert sha256(raw).hexdigest()==old['residualSHA256']=='a6a9b81d261660c23e96353646a796d2ac12bd418289f62abe6c3b943709e0eb'
frames={(q['h'],q['stream'],q['frame']):q for q in json.loads(load(p/'EXP1670/proof.json.xz'))['frames']}
groups={1852:('delta.json','INTERSECTION_DATA.values','f',
              {'intersectionData.exactLiteralTranslatedBSurfaceChartVProjectionBE64'},8),
        1853:('delta.json','ATTRIB_DEF.next','p',{'localAttribDef.nextCheckedLocalDefinition'},2),
        1854:('delta.json.xz','CYLINDER.sense','c',
              {'localCYLINDER.sense.literalPlusOctet','localCYLINDER.sense.literalMinusOctet'},1)}
patch=defaultdict(list)
for n,(f,k,typ,valid,size) in groups.items():
    seen=set()
    for h,s,i,*rest in json.loads(named(n,f)):
        key=h,s,i
        assert key in frames and key not in seen
        seen.add(key)
        if len(rest)==2:assert rest[0]==frames[key]['expandedDigest']
        for a,z,label,e,state in rest[-1]:
            assert e==n and state=='plain' and label in valid and z-a==size
            assert 0<=a<z<=frames[key]['bytes']
            patch[key].append((a,z,k,typ,n))
prior,after,used=Counter(),Counter(),Counter()
seen=set()
with out.open('x') as f:
    for h,s,i,rows in map(json.loads,raw.splitlines()):
        key=h,s,i
        assert key in frames and key not in seen
        seen.add(key)
        P=sorted(patch[key])
        assert all(u[1]<=v[0] for u,v in zip(P,P[1:]))
        assert rows==sorted(rows) and all(u[1]<=v[0] for u,v in zip(rows,rows[1:]))
        starts=[x[0] for x in rows]
        inside=defaultdict(list)
        for a,z,k,typ,n in P:
            j=bisect_right(starts,a)-1
            assert j>=0 and rows[j][0]<=a<z<=rows[j][1] and rows[j][2:]==[k,typ],(key,a,z,k,typ)
            inside[j].append((a,z));used[n]+=z-a
        new=[]
        for j,(a,z,k,typ) in enumerate(rows):
            prior[k+'|'+typ]+=z-a
            start=a
            assert 0<=a<z<=frames[key]['bytes']
            for u,v in inside[j]:
                if start<u:new.append([start,u,k,typ])
                start=v
            if start<z:new.append([start,z,k,typ])
        for x,y,k,typ in new:after[k+'|'+typ]+=y-x
        f.write(json.dumps([h,s,i,new],separators=(',',':'))+'\n')
assert seen==frames.keys() and len(seen)==289
assert dict(prior)==old['remainingByDeclaredField']
assert used=={1852:24,1853:2,1854:4699}
assert sum(prior.values())-sum(used.values())==sum(after.values())
print(json.dumps(dict(priorSHA256=sha256(raw).hexdigest(),residualSHA256=sha256(out.read_bytes()).hexdigest(),
                      before=sum(prior.values()),remaining=sum(after.values()),frameCount=len(seen),
                      addedByExperiment=used,remainingByDeclaredField=after),sort_keys=True,separators=(',',':')))
