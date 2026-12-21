"""Keep raw sign counts and guarded direction comparisons separate."""
from collections import Counter
import json,sys
mode=sys.argv[1]
z=json.load(sys.stdin)
frames=z['frames'] if mode=='original' else z
summary=Counter(); out=[]
for f in frames:
    a,o=f['associations'],f['orders']
    if not a:
        assert not o
        continue
    summary.update(f['counts'])
    summary.update('octet'+str(x[2]) for x in a)
    summary.update('indexBytes'+str(x[3]) for x in a)
    for i,j,fat,sat,face,surface,lo,hi in o:
        lower,upper=lo[-1],hi[-1]
        assert lower in (-1,1) and upper in (-1,1)
        same=lambda x:lower==x and upper==-x
        F=1 if face==43 else -1
        S=1 if surface==43 else -1
        P=F*S
        summary['opposedWinding']+=lower==-upper
        summary['faceOnly']+=same(F)
        summary['surfaceOnly']+=same(S)
        summary['product']+=same(P)
        summary['minusSurface']+=S==-1
        summary['productMinusSurface']+=S==-1 and same(P)
        summary['faceOnlyMinusSurface']+=S==-1 and same(F)
        summary['reverseProduct']+=same(-P)
    out.append([f['h'],f['stream'],f['frame'],f['streamDigest'],f['expandedDigest'],a,o])
if mode=='original':assert len(frames)==289
assert len(out)>1 and summary['cylinders']==summary['octet43']+summary['octet45']
assert not summary['shiftedCompound']
print(json.dumps(dict(summary=summary,frames=out),sort_keys=True,separators=(',',':')))
