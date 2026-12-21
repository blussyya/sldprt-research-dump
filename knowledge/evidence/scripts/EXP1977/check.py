from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

def data(root,number,name):
    q=root/f"EXP{number}"
    manifest={f:h for h,f in (r.split(maxsplit=1)for r in (q/"SHA256SUMS").read_text().splitlines())}
    b=(q/name).read_bytes()
    assert sha256(b).hexdigest()==manifest[name]
    return lzma.decompress(b)if name.endswith(".xz")else b

def line(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()+b"\n"

p=Path(sys.argv[1]);a,b=(json.loads(Path(q).read_bytes())for q in sys.argv[2:4])
pre=data(p,1975,"residual.ndjson.xz")
prior=json.loads(data(p,1975,"counts.json"))
assert prior["remaining"]==78333 and prior["residualSHA256"]==sha256(pre).hexdigest()
from1969=data(p,1969,"residual.ndjson.xz")
before,native={},{}
for source,out in ((from1969,before),(pre,native)):
    for h,i,j,rr in map(json.loads,source.splitlines()):
        k=h,i,j
        assert k not in out
        out[k]=rr
assert set(before)==set(native) and len(native)==289
targets=lambda r:[x for x in r if x[2:]==["INTERSECTION_DATA.values","f"]]
assert all(targets(before[k])==targets(native[k])for k in native)
assert sum(z-a for rr in native.values()for a,z,*_ in targets(rr))==71232
pending=defaultdict(list)
summary={}
for dataset,rows in (("original",a),("net",b)):
    T=Counter();shifts=0;frames=set();passed=0
    for n in rows:
        Q=n["counts"]
        h,i,j=n["h"],n["stream"],n["frame"]
        assert (h,i,j)not in frames;frames.add((h,i,j))
        assert len(n["rows"])==Q.get("encoded null",0)
        T.update(Q)
        for x,y,ident,own,chart,guard,bad in n["rows"]:
            assert y-x==8 and ident>0
            shifts+=len(bad)
            if not guard:continue
            assert own>0 and chart>0 and not bad
            passed+=1
            if dataset=="original":
                rr=targets(native[h,i,j])
                assert any(lo<=x<y<=hi and (x-lo)%8==0 for lo,hi,*_ in rr)
                pending[h,i,j].append((x,y))
    summary[dataset]=dict(counts=T,frames=len(frames),accepted=passed,shiftedRawEquals=shifts)
assert summary["original"]["counts"]["checked values"]==8904
assert summary["original"]["counts"]["encoded null"]==38
out=bytearray(); delta=[]; n=0;left=Counter()
for (h,i,j),rr in native.items():
    k=h,i,j
    extra=sorted(pending.pop(k,[]));oldStarts=[q[0]for q in rr];hits=defaultdict(list)
    for x,y in extra:
        v=bisect_right(oldStarts,x)-1
        lo,hi,name,t=rr[v]
        assert v>=0 and lo<=x<y<=hi and (name,t)==("INTERSECTION_DATA.values","f")
        hits[v].append((x,y))
    after=[]
    for v,(x,y,name,t)in enumerate(rr):
        leftAt=x
        for a,b in hits[v]:
            assert leftAt<=a<b<=y
            if leftAt<a:after.append([leftAt,a,name,t])
            leftAt=b
        if leftAt<y:after.append([leftAt,y,name,t])
    for x,y,name,t in after:left[name+"|"+t]+=y-x
    out.extend(line([h,i,j,after]))
    if extra:
        n+=len(extra)
        delta.append([h[:8],i,j,[[x,y,"intersectionData.literalNullDoubleBE64",1977,"plain"]for x,y in extra]])
assert not pending and n==summary["original"]["accepted"]
assert sum(left.values())==78333-8*n and left["INTERSECTION_DATA.values|f"]==71232-8*n
d=line(delta)
summary.update(prior=78333,remaining=sum(left.values()),remainingByDeclaredField=left,frames=289,
               added=n*8,priorSHA256=prior["residualSHA256"],residualSHA256=sha256(out).hexdigest(),
               deltaSHA256=sha256(d).hexdigest())
print(line(summary).decode(),end="")
if len(sys.argv)==5:
    q=Path(sys.argv[4])
    for name,raw in (("delta.json.xz",d),("residual.ndjson.xz",out)):
        with (q/name).open("xb")as f:f.write(lzma.compress(raw))
