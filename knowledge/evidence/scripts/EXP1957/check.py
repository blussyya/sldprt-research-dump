from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

p=Path(sys.argv[1])
orig,net=(json.loads(Path(f).read_bytes()) for f in sys.argv[2:4])
base=lzma.decompress((p/"EXP1933/residual.ndjson.xz").read_bytes())
before=sha256(base).hexdigest()
assert before=="676272bd3ad4bd596fb6aa339713ebd041213af279ca523ac338991f610ffe64"
names={
    "LIST.finger_index":("d","localPointerList.fingerIndexBE32",4),
    "LIST.notransmit":("l","localPointerList.notransmitLogical",1),
    "POINTER_LIS_BLOCK.index_map_offset":("d","localPointerListBlock.indexMapOffsetBE32",4)
}
states={}
summary={}
for group,rows in (("original",orig),("net",net)):
    uses=defaultdict(Counter)
    shifted=Counter()
    lists=Counter()
    save=defaultdict(set)
    for r in rows:
        assert not r.get("refusal")
        if group=="original":
            key=(r["h"],r["stream"],r["frame"])
            assert key not in states
            states[key]={}
        for label,a,z,kind,value,n,shifts in r["roles"]:
            k,_,width=names[label]
            assert kind==k and z-a==width
            assert all(d in {-4,-2,2,4} for d in shifts)
            uses[label][value]+=1
            shifted[label]+=len(shifts)
            save[label].add(r["code"])
            if group=="original":
                assert (a,z) not in states[key]
                states[key][a,z]=(label,kind)
        for _n,owner,typ,N,_,blocks,entries,done,why,finger,index in r["lists"]:
            lists["lists"]+=1
            lists["owner "+owner]+=1
            lists["finger "+finger]+=1
            lists["exact count" if done and entries==N else "unproved count"]+=1
            if why:lists["stop "+why]+=1
            if index is not None:
                lists["finger in nominal range" if N is not None and 1<=index<=max(1,N)
                      else "finger outside nominal range"]+=1
    summary[group]={"framesWithFields":len(rows),"fieldValues":uses,
                    "shiftedValueCoincidences":shifted,"saveCodes":{k:sorted(v)for k,v in save.items()},
                    "listChecks":lists}
assert len(states)==289
out=[]
residual=[]
removed=Counter()
left=Counter()
for h,i,j,rr in map(json.loads,base.splitlines()):
    key=h,i,j
    marks=states.pop(key)
    ds=[];remain=[]
    for a,z,k,t in rr:
        if k in names:
            assert marks.pop((a,z))==(k,t) and z-a==names[k][2]
            ds.append([a,z,names[k][1],1957,"plain"])
            removed[k]+=z-a
        else:
            assert (a,z) not in marks
            remain.append([a,z,k,t]);left[k+"|"+t]+=z-a
    assert not marks and len(ds)==3
    out.append([h[:8],i,j,ds])
    residual.append(canonical([h,i,j,remain]))
assert not states and removed=={"LIST.finger_index":1156,"LIST.notransmit":289,"POINTER_LIS_BLOCK.index_map_offset":1156}
assert sum(removed.values())==2601 and sum(left.values())==85495
d=canonical(out)+b"\n"; rr=b"\n".join(residual)+b"\n"
summary.update(prior=88096,priorSHA256=before,remaining=85495,residualSHA256=sha256(rr).hexdigest(),deltaSHA256=sha256(d).hexdigest(),
               frameCount=289,added=sum(removed.values()),addedByDeclaredField=removed,remainingByDeclaredField=left)
print(canonical(summary).decode())
if len(sys.argv)==5:
    q=Path(sys.argv[4])
    with (q/"delta.json.xz").open("xb") as f:f.write(lzma.compress(d))
    with (q/"residual.ndjson.xz").open("xb") as f:f.write(lzma.compress(rr))
