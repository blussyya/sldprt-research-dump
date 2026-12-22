from pathlib import Path
import json,sys

rank,docs=Path(sys.argv[1]),Path(sys.argv[2])
R={(h,i,c,a,z):n for h,i,c,a,z,l,r,n,t in json.loads(rank.read_bytes())['rows']
   if (l,r)==('copiedNamingLink.savedSecond','longParameterBlock.firstMarkerUnknown') and t=='Config-N-ResolvedFeatures'}
o=json.loads((docs/'original.json').read_bytes());n=json.loads((docs/'net.json').read_bytes())
assert len(o['rows'])==56 and len(n['rows'])==37
assert not ({x[0] for x in o['rows']}&{x[0] for x in n['rows']})
assert all(r[7] and not (r[9] or r[10]) for r in o['rows']+n['rows'])
result=[]
for h,i,c,a,z,u,f,ok,current,shift,wordShift,digest in o['rows']:
    assert a<u<u+4<z<=R[h,i,c,a,z] and f-u==95 and z-f in (76,80) and len(digest)==64
    result.append([h,i,u,u+4,'modernParameterLead.savedHistoryReleaseLE32','outside',
                   a,z,'copiedNamingLink.savedSecond','longParameterBlock.firstMarkerUnknown',digest])
print(json.dumps(sorted(result),separators=(',',':')))
