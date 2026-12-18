"""Read D1 and the corresponding placement in each checked Move Face record."""
from pathlib import Path
import json
import math
import os
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f"EXP{i}") for i in (183,192,195,790)]
from parameters import candidates,features_tag,inputs
from verify_template_radii import read_parameter

R={
    40:(1,23244),51:(2,59914),55:(4,63249),71:(5,66500),
    81:(6,71713),83:(7,74792),85:(8,78487),
}


def read(root,maps):
    f,=[f for f in inputs(root,maps) if f["sha"].startswith("51065319")]
    assert f["version"]==10000
    s=f["streams"][8]
    assert s["type"]=="Config-N-ResolvedFeatures"
    b=s["data"];names=list(candidates(b,features_tag(b)))
    found=[]
    for e,z in zip(names,names[1:]):
        a,k,name=e[0],e[2],e[3]
        if k not in R:continue
        n,d=R[k]
        assert name==f"Move Face{n}"
        at,v=read_parameter(b,d-32,"D1")
        assert at==d and 0<v<.01
        p=d+156
        assert a<d<p+104<z[0]
        q=struct.unpack_from("<13d",b,p)
        assert all(math.isfinite(x) for x in q) and q[-1]==1.
        M=[q[i:i+3]for i in (0,3,6)]
        assert all(abs(sum(x*y for x,y in zip(M[i],M[j]))-(i==j))<1e-12 for i in range(3)for j in range(3))
        found.append(dict(file=f["sha"],stream=s["id"],owner=k,name=name,featureAt=a,d1At=d,d1=v,
                          placementAt=p,fields=[[d,d+8,"distanceMetres"],[p,p+72,"rotation"],
                                                [p+72,p+96,"translationMetres"],[p+96,p+104,"unitScale"]],
                          native=dict(M=M,t=q[9:12])))
    assert len(found)==len(R)
    return found


if __name__=="__main__":
    rows=read(*map(Path,sys.argv[1:]))
    if os.environ.get("NATIVE")!="1":
        for x in rows:del x["native"]
    print(json.dumps(rows,indent=2))
