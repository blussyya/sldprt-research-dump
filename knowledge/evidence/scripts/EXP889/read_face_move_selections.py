"""Read the counted Move Face selections and their placements."""
from pathlib import Path
import json
import math
import os
import re
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f"EXP{i}")for i in (183,192,195,790)]
from parameters import candidates,features_tag,inputs
from verify_template_radii import read_parameter

SPEC=[
    (1748,478201,481404,480109,479123,132,1,527),
    (324,667423,672852,671557,668619,116,8,319),
]
TAG=bytes.fromhex("b6832d8002000000400000")


def read(root,maps):
    f,=[z for z in inputs(root,maps) if z["sha"].startswith("4803f393")]
    assert f["version"]==16000
    s=f["streams"][9];b=s["data"]
    assert s["type"]=="Config-N-ResolvedFeatures"
    A={k:(p,n)for p,_,k,n in candidates(b,features_tag(b))}
    result=[]
    for owner,start,z,d,first,atom,count,old_owner in SPEC:
        assert A[owner][0]==start and A[owner][1].startswith("Déplacer la face")
        assert min(p for p,_ in A.values() if p>start)==z
        p,amount=read_parameter(b,d-32,"D1")
        assert p==d and amount>0
        i=p+156
        assert i+104<z
        q=struct.unpack_from("<13d",b,i)
        assert all(math.isfinite(x)for x in q) and q[-1]==1
        M=[q[k:k+3]for k in (0,3,6)]
        assert all(abs(sum(a*b for a,b in zip(M[i],M[j]))-(i==j))<1e-12 for i in range(3)for j in range(3))
        assert b[first-11:first]==TAG
        assert struct.unpack_from("<H",b,first-13)==(count,)
        body=struct.pack("<2I",atom,atom)
        matches=[start+m.start()+len(TAG) for m in re.finditer(re.escape(TAG+body),b[start:d-32])]
        assert len(matches)==count and matches[0]==first
        assert matches==[first+280*j for j in range(count)]
        old_ref=[]
        if count==8:
            # The same Archive feature word follows the common name header in all eight rows.
            for a in matches:
                assert b[a+145:a+149]==bytes.fromhex("42804500")
                assert struct.unpack_from("<I",b,a+149)==(old_owner,)
                old_ref.append(a+149)
        ranges=[[first-13,first-11,"selectionCount"],[p,p+8,"distanceMetres"],
                [i,i+72,"rotation"],[i+72,i+96,"translationMetres"],[i+96,i+104,"unitScale"]]
        ranges += [[a,a+8,"pairedSourceBodyAtoms"]for a in matches]
        ranges += [[a,a+4,"earlierOwnerReference"]for a in old_ref]
        result.append(dict(file=f["sha"],stream=s["id"],owner=owner,featureAt=start,distanceAt=p,
                           distance=amount,placementAt=i,sourceAtom=atom,sourceOwner=old_owner,count=count,
                           selectionStart=first,atomRows=matches,ownerRows=old_ref,fields=ranges,
                           native=dict(M=M,t=q[9:12])))
    return result


if __name__=="__main__":
    result=read(*map(Path,sys.argv[1:]))
    if os.environ.get("NATIVE")!="1":
        for r in result:del r["native"]
    print(json.dumps(result,indent=2))
