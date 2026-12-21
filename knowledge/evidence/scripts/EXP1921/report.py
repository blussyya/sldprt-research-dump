import json,sys
rows=[]
for q in json.load(sys.stdin):
    r={k:q[k] for k in ('file','stream','code','gap','poseAt','feature','rfSHA256')}
    r.update({k:q[k] for k in ('config','states','refused','matchingName','otherCoplanar','shiftedMatches','reason') if k in q})
    r['matches']=[{k:y[k] for k in ('state','face','pointBitExact','normalBitExact','orientationDot','oppositeComponentsExact','oppositeBitExact')} for y in q.get('matched',[])]
    rows.append(r)
print(json.dumps(rows,sort_keys=True,separators=(',',':')))
