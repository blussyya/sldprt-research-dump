"""Select only independently named collision groups with multiple ordinary sources."""
import json,sys
x=json.load(sys.stdin)
assert len(x['witness'])==21
result=[]
for h,g,c,ids,flag,active,prior,opts,*_ in x['witness']:
    ordinary=[i for i,x in opts if x['ordinary']==1]
    if len(ordinary)<2:continue
    assert active is not None
    result.append(dict(h=h,g=g,c=c,active={'id':active},activeCandidateIds=ordinary))
assert len(result)==4 and sum(len(r['activeCandidateIds']) for r in result)==10
print(json.dumps(result,separators=(',',':')))
