"""Keep digest and exact comparator outcomes, not coordinates or feature labels."""
import json,sys
out=[]
for r in json.load(sys.stdin):
    q={k:r[k] for k in ('file','stream','code','gap','poseAt','feature','rfSHA256','config','states','refused',
                         'matchingName','shiftExact','otherBit','shiftedMatches','reason') if k in r}
    q['matches']=[{k:m[k] for k in ('state','face','faceSense','planeSense','pointBitExact','normalBitExact','oppositeBitExact')} for m in r.get('matched',[])]
    out.append(q)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
