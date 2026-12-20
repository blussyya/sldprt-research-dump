"""Keep only exact directed copies in the guarded configuration."""
import json
import sys

R=json.load(open(sys.argv[1]))
assert len(R)==3
out=[]
for r in R:
    found=[x for x in r['matched']if x['pointBitExact'] and x['normalBitExact'] and x['orientationDot']==1]
    if not found:
        continue
    assert r['shiftedMatches']==0 and len(found)==len(r['matched'])
    a,z=r['gap']
    p=r['poseAt']
    assert a<=p<p+48<=z
    out.extend([[r['file'],r['stream'],p,p+24,'linkedPlanePose.nativePlanePointMetresF64'],
                [r['file'],r['stream'],p+24,p+48,'linkedPlanePose.nativeParallelNormalF64']])
assert len(out)==4 and sum(z-a for h,i,a,z,k in out)==96
print(json.dumps(sorted(out),separators=(',',':')))
