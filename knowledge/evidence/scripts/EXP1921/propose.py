from hashlib import file_digest
import json,sys
src,proof,prev=sys.argv[1:]
scope={(h,c,i,a,z) for h,c,i,a,z in json.load(open(src))['rows']}
with open(prev,'rb') as f:
    assert file_digest(f,'sha256').hexdigest()=='e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f'
earlier=json.load(open(prev))
known={(h,i):r for h,i,j,r in earlier if j is None}
assert len(scope)==207 and sum(z-a for h,c,i,a,z in scope)==41491
assert all(z<=x or a>=y for h,c,i,a,z in scope for x,y,*_ in known.get((h[:8],i),()))
rows=[]
for r in json.load(open(proof)):
    a,z=r['gap']; p=r['poseAt'];h,c,i=r['file'],r['code'],r['stream']
    assert (h,c,i,a,z) in scope
    exact=[q for q in r['matches'] if q['pointBitExact'] and q['normalBitExact'] and q['orientationDot']==1]
    if not exact:continue
    assert len(exact)==len(r['matches']) and not r['shiftedMatches'] and a<=p<p+48<=z
    rows.append([h[:8],i,None,[[p,p+24,'linkedPlanePose.nativePlanePointMetresF64',1921,'outside'],
                            [p+24,p+48,'linkedPlanePose.nativeParallelNormalF64',1921,'outside']]])
assert len(rows)==1
print(json.dumps(rows,separators=(',',':')))
