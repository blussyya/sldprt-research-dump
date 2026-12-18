"""Read the three coincident datum scopes and their repeated frame."""
from pathlib import Path
import json
import math
import os
import re
import struct
import sys

P = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P / k) for k in ("EXP183", "EXP192", "EXP195")]
from parameters import candidates, features_tag, inputs

FILE = "51065319"
GUID = bytes.fromhex("231dd571da8148a2a85898b21b89ef99")
SPECS = (
    ("Front", 27, 7022, 10632, 7418, 10119, 10373),
    ("Top", 30, 10632, 11766, 10984, 11297, 11551),
    ("Right", 33, 11766, 12928, 12122, 12391, 12645),
)
T = 1e-12


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def pose(b,offset):
    x=struct.unpack_from("<13d",b,offset)
    assert all(math.isfinite(v) for v in x) and x[-1]==1.
    R=[x[p:p+3] for p in (0,3,6)]
    assert all(abs(dot(R[i],R[j])-(i==j))<T for i in range(3) for j in range(3))
    return R,x[9:12]


def origin(M,v):
    return [-dot(r,v) for r in M]


def read(root,maps):
    f,=[f for f in inputs(root,maps) if f["sha"].startswith(FILE)]
    assert f["version"]==10000
    s=f["streams"][8]
    assert s["type"]=="Config-N-ResolvedFeatures"
    b=s["data"]
    names={(p,k,n) for p,_,k,n in candidates(b,features_tag(b))}
    assert (24531,43,"Surface-Offset2") in names and (57828,51,"Move Face2") in names
    pattern=b[SPECS[0][5]:SPECS[0][5]+104]
    normals,translations,local_origin=[],[],[]
    rows=[]
    for name,owner,a,z,p,c,q in SPECS:
        assert (a,owner,name) in names
        assert a<p<c<q<q+104<z
        assert pattern==b[c:c+104]
        R,t=pose(b,p)
        normals.append(tuple(row[-1] for row in R))
        translations.append(t[-1])
        assert abs(t[0])+abs(t[1])<T
        S,u=pose(b,q)
        assert math.dist(normals[-1],tuple(row[-1] for row in S))<T
        assert abs(t[-1]-u[-1])<T
        local_origin.append(origin(S,u))
        rows.append(dict(name=name,owner=owner,first=p,common=c,second=q))
    assert all(abs(dot(normals[i],normals[j])-(i==j))<T for i in range(3) for j in range(3))
    reconstruct=lambda t: [-dot(v,t) for v in zip(*normals)]
    centre=reconstruct(translations)
    M,C=pose(b,SPECS[0][5])
    exact=[math.dist(centre,C)]+[math.dist(P,centre) for P in local_origin]
    assert max(exact)<1e-15
    shifted=reconstruct([translations[0]+1e-6,*translations[1:]])
    wrong_order=reconstruct([translations[1],translations[2],translations[0]])
    controls=[math.dist(centre,shifted),math.dist(centre,wrong_order)]
    assert min(controls)>1e-7
    a,z=24531,57828
    next_frame=b[28500:28604]
    guide=[]
    for m in re.finditer(re.escape(next_frame),b[a:z]):
        q=a+m.start()
        assert b[q-4:q]==bytes.fromhex("00010001")
        assert b[q+219:q+235]==GUID
        R,t=pose(b,q)
        rotation_error=max(math.dist(a,b) for a,b in zip(R,M))
        te=math.dist(centre,t)
        assert rotation_error<1e-15 and te<1e-15
        guide.append(dict(pose=q,cacheAt=q+215,axisError=rotation_error,pointError=te))
    assert len(guide)==14
    fields=[]
    for name,p in [(k,x[src]) for x in rows for src,k in (
        ("first","datumPlane"),("common","sharedPlacement"),("second","centredPlacement"))] + [
            ("copiedOffsetPlacement",x["pose"]) for x in guide]:
        fields += [[p,p+72,name+"Rotation"],[p+72,p+96,name+"TranslationMetres"],[p+96,p+104,name+"Scale"]]
    return dict(file=f["sha"],version=f["version"],stream=s["id"],rows=rows,checkedOffsetFrames=guide,
                commonPointError=exact[0],relativeOriginErrors=exact[1:],controls=controls,fields=fields,
                native=dict(normals=normals,translations=translations))


if __name__=="__main__":
    x=read(*map(Path,sys.argv[1:]))
    if os.environ.get("NATIVE")!="1":
        del x["native"]
    print(json.dumps(x,indent=2))
