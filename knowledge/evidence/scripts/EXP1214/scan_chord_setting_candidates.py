from collections import Counter, defaultdict
from math import isfinite
from pathlib import Path
import json
import lzma
import re
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/"EXP183"))
from arrays import inputs

TEXT=re.compile(rb"(?:[ -~]\x00){6,}")
TAG=re.compile(rb"\xff\xff(.{4})([A-Za-z_][A-Za-z0-9_]{2,63}_c)",re.S)
ALLOW={"Config-N","CMgr","Header2","Header","Config-N-ModelHeader","ISolidWorksInformation","ModelStamps","Options"}

def update(F,k,v,q):
    if not isfinite(v) or v<=0 or v>=1e12:
        return
    lo=q["bounds"]
    D=q["source"]["diagonalMetres"] if q["source"] else None
    known=[("metres",v),("millimetres",v/1000)]
    if D is not None:known.append(("boxFraction",v*D))
    if D is not None and 1<=v<=105 and v==round(v):
        known.extend((("quality025",.025*D/(6+1.6*v)),("quality050",.05*D/(6+1.6*v))))
    for label,value in known:
        hits=any(low<=value<high for low,high in lo)
        if hits:
            F[k,label].add(q["key"])

def frames(b):
    mask=bytearray(len(b))
    for m in TEXT.finditer(b):
        a,z=m.span()
        mask[a:z]=b"\x01"*(z-a)
    anchors=[("head",0,0,min(len(b),720)),("tail",len(b),max(0,len(b)-512),len(b))]
    tags=defaultdict(list)
    for m in TAG.finditer(b):
        if int.from_bytes(m[1][2:],"little")!=len(m[2]):continue
        tags[m[2].decode("ascii")].append(m.end())
    for k,places in tags.items():
        if len(places)==1:
            p=places[0]; anchors.append((k,p,max(0,p-48),min(len(b),p+400)))
    return mask,anchors

def main(root,maps,intervals,dest):
    D=json.loads(lzma.decompress(intervals.read_bytes()))
    W=defaultdict(list)
    for q in D["cases"]:
        b=[(lo,hi)for step,minimum,lo,hi in q["intervals"] if step==1 and minimum in (12,24) and hi>lo]
        assert b
        q.update(bounds=b,key=q["part"]+":"+str(q["body"])+":"+q["partition"]+":"+str(q["writer"]))
        W[q["part"]].append(q)
    F=defaultdict(set)
    training=set()
    held=set()
    nbody=defaultdict(list)
    for part,V in W.items():
        for q in V:
            (training if int(part[0],16)<8 else held).add(q["key"])
            nbody[part,q["partition"]].append(q)
    ntrain,nheld=len(training),len(held)
    scopes=Counter()
    for f in inputs(root,maps):
        h=f["sha"][:8]
        Q=W.pop(h,())
        if not Q:continue
        for s in f["streams"]:
            k=s["type"]
            b=s["data"]
            if k not in ALLOW or not b:continue
            targets=[q for q in Q if k not in ("Config-N","Config-N-ModelHeader")or
                     q["partition"].removesuffix("-Partition")==s["name"].removesuffix("-ModelHeader")]
            if not targets:continue
            scopes[k]+=1
            m,anchors=frames(b)
            for label,base,start,stop in anchors:
                for fmt,nm,width in (("<f","f32",4),("<d","f64",8),("<H","u16",2),("<I","u32",4)):
                    unpack=struct.Struct(fmt).unpack_from
                    for a in range(start,stop-width+1):
                        if any(m[a:a+width]):continue
                        v,=unpack(b,a)
                        if nm.startswith("u") and v>105:continue
                        # Skip integer values from the physical-unit reads.
                        if nm.startswith("u") and not v:continue
                        for q in targets:
                            update(F,(k,label,a-base,nm),v,q)
    assert not W
    rows=[]
    for (key,mode),found in F.items():
        if len(found)<3:continue
        n0,n1=len(found&training),len(found&held)
        rows.append(dict(address=key,mode=mode,training=n0,held=n1,files=len({q[:8]for q in found}),
                         matched=sorted(found)))
    rows.sort(key=lambda r:(-r["training"],-r["held"],r["address"],r["mode"]))
    same=[]
    for k,q in sorted(nbody.items()):
        if len(q)<2:continue
        lower=sorted({lo for r in q for lo,hi in r["bounds"]})
        overlap=any(all(any(lo<=x<hi for lo,hi in r["bounds"])for r in q)for x in lower)
        same.append((k,len(q),overlap))
    result=dict(training=ntrain,held=nheld,streams=scopes,matched=len(F),rows=rows,
                multiBodyConfigGroups=same)
    dest.write_text(json.dumps(result,separators=(",",":"),sort_keys=True)+"\n")
    print(json.dumps({**{k:v for k,v in result.items()if k!="rows"},"top":rows[:15]},indent=1))

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
