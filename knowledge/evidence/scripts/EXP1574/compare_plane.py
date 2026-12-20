"""Check the nested plane against its indexed feature and stamped archive copy."""
from collections import defaultdict
from pathlib import Path
import base64
import json
import math
import struct
import sys

scripts, scope, match = map(Path, sys.argv[1:4])
sys.path[:0] = [str(scripts/x) for x in ("EXP225", "EXP195", "EXP170")]
from names import candidates, features_tag
from parameters import keyword
from placements import planes

gaps = {(h,i,a,z) for g in json.loads(scope.read_text()) for h,i,c,a,z in g["rows"]}
entries = defaultdict(list)
for row in json.loads(match.read_text())["rows"]:
    entries[row["file"],row["index"]].append(row)
out = []
for line in sys.stdin:
    h,i,c,n,j,raw,lw,kw = json.loads(line)
    items = entries.pop((h,i), [])
    if not items:
        continue
    b = base64.b64decode(raw)
    L = planes(dict(data=base64.b64decode(lw)),c)
    K = keyword(dict(type="KeyWords",data=base64.b64decode(kw),parts=[]))[0]
    indexed = {p:k for p,_,k,name in candidates(b,features_tag(b)) if (k,name) in K}
    for q in items:
        a,z = q["start"],q["end"]
        assert (h,i,a,z) in gaps and n == q["config"] and j == q["lwIndex"]
        root, second, pose, rot, trans = q["offsets"]
        ident, stamp = struct.unpack_from("<II",b,root)
        assert [ident,stamp] == q["source"]
        feature_at, early_pose, early_link = 8551, 8894, 165267
        assert indexed[feature_at] == ident
        assert indexed[z] == q["after"] and indexed[z] != ident
        assert struct.unpack_from("<II",b,early_link) == (ident,stamp)
        def ranges(p):
            return [(p,24),(p+24,24),(p+49,72),(p+121,24)]
        target = ranges(pose)
        assert (rot,trans) == (target[2][0],target[3][0])
        earlier = ranges(early_pose)
        linked = ranges(early_link+14)
        results = []
        shifts = (-4,-2,2,4)
        for (p,width),(u,_),(v,_),expected in zip(target,earlier,linked,L[ident]):
            T = struct.Struct("<"+"d"*(width//8))
            got = T.unpack_from(b,p)
            assert got == T.unpack_from(b,u) == T.unpack_from(b,v) == expected
            results.append(dict(target=[p,p+width],typedFeatureFrameAt=u,stampedCopyFrameAt=v,
                                exactLWBits=b[p:p+width]==T.pack(*expected),
                                sameEarlierBits=b[p:p+width]==b[u:u+width],
                                sameStampedBits=b[p:p+width]==b[v:v+width],
                                shiftedNumericalMatches=[d for d in shifts if T.unpack_from(b,p+d)==expected]))
        alternative = [k for k,p in L.items() if k!=ident and p==L[ident]]
        assert not alternative and all(not v["shiftedNumericalMatches"] for v in results)
        bounds_at, copy_at = pose-32, early_link+168
        assert b[bounds_at:pose]==b[copy_at:copy_at+32]
        proposed = [[root,root+4,"parameterPlane.referenceFeatureIdLE32"]]
        for (p,w), tag in zip(target,("originMetres","normal","rotation","translationMetres")):
            proposed.append([p,p+w,"parameterPlane."+tag+"F64"])
        assert all(a<=x<y<=z for x,y,_ in proposed)
        out.append(dict(file=h,stream=i,saveCode=c,config=n,gap=[a,z],
                        featureNodeAt=feature_at,featureIdAt=root,featureId=ident,
                        savedSecondAt=second,savedSecondCopyAt=early_link+4,
                        alternativePlaneIds=alternative,fields=results,
                        unnamedContextCopy=[bounds_at,copy_at,32],proposed=proposed))
assert not entries and len(out)==1
print(json.dumps(out,separators=(",",":"),sort_keys=True))
