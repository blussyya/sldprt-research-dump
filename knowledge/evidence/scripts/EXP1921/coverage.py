"""Apply only the two pose triples to the authenticated outside range."""
from hashlib import sha256
from pathlib import Path
import json, lzma, sys

p=Path(sys.argv[1])
here=Path(__file__).resolve().parent
previous=(p/'EXP1908/counts.json').read_bytes()
counts=json.loads(previous)
assert counts['remainingBytes']=={'expanded':683,'extracted':6692453}
assert counts['remainingResolvedFeatures']==3725146
whole=lzma.decompress((p/'EXP1908/delta.json.xz').read_bytes())
assert sha256(whole).hexdigest()==counts['deltaSHA256']=='e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f'
raw=(here/'delta.json').read_bytes()
scope=json.loads((here/'scope.json').read_bytes())['rows']
proof=[r for r in json.loads((here/'proof.json').read_bytes()) if any(
    row['pointBitExact'] and row['normalBitExact'] and row['orientationDot']==1 for row in r['matches'])]
assert len(proof)==1
row,=proof
h8,i,j,spans=json.loads(raw)[0]
assert len(json.loads(raw))==1 and h8==row['file'][:8] and i==row['stream'] and j is None
bounds=[a for h,c,s,*a in scope if (h,c,s)==(row['file'],row['code'],i) and a==row['gap']]
assert len(bounds)==1
[lo,hi]=bounds[0]
p0=row['poseAt']
assert lo<=p0<p0+48<=hi
for h,k,sec,old in json.loads(whole):
    if (h,k,sec)==(h8,i,j):
        for a,z,*_ in old:assert z<=p0 or a>=p0+48
assert spans==[
    [p0,p0+24,'linkedPlanePose.nativePlanePointMetresF64',1921,'outside'],
    [p0+24,p0+48,'linkedPlanePose.nativeParallelNormalF64',1921,'outside']]
counts['remainingBytes']['extracted']-=48
counts['remainingResolvedFeatures']-=48
counts['deltaSHA256']=sha256(raw).hexdigest()
counts['addedPlanePoseBytes']=48
counts['priorCountsSHA256']=sha256(previous).hexdigest()
print(json.dumps(counts,separators=(',',':'),sort_keys=True))
