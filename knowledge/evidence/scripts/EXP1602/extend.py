"""Join whole selected proof rows without changing their acceptance scope."""
from collections import Counter
import json
import lzma
import sys

a,b,c,m=sys.argv[1:]
base=json.load(open(a))
P=json.load(lzma.open(b))
H=json.load(open(c))
R={(r['h'],r['sel']['selected']):r for r in json.load(lzma.open(m))['rows'] if r.get('native')}
data=[dict(x,bodies=1)for x in base['parts']]
seen={(x['file'],x['config'])for x in data}
assert len(seen)==109
def append(x,name,bodies,faces,controls):
    key=x['h'],x['config']
    assert key not in seen
    src=R[key]
    assert src['group']==x['group'] and src['code']==x['code']
    assert src['native']['bodies']==bodies and src['native']['faces']==faces and src['native']['errors']==0
    seen.add(key)
    data.append(dict(file=x['h'],config=x['config'],version=x['code'],cohort=x['group'],family=name,
        bodies=bodies,faces=faces,controls=controls))
good=[x for x in P if x['status']=='complete disjoint exact coaxial shells']
assert len(good)==1
q,=good
p=q['coaxial']
assert len(p)==3 and {x['body']for x in p}=={2,6,36}
assert all(x['solidFaceChain']==x['voidReversedFaceChain'] and x['ringCount']==4 for x in p)
assert len(q['boxPairs'])==3 and all(x['tubeSeparation'][0] in (-1,1)for x in q['boxPairs'])
append(q,'separated coaxial tubes',3,sum(x['faces']for x in p),dict(separatedPairs=3,rings=12))
good=[x for x in H if x['status']=='exact whole tangent hemisphere shell']
assert len(good)==1
q,=good
assert q['solidFaceChain']==q['voidReversedFaceChain'] and q['sphere']['retainsNativeSphereRadius']
assert q['sphere']['otherNativeSegmentsStrictlyOutsideOpenHemisphereAxialRange']
append(q,'tangent hemisphere and stepped cylinder',1,len(q['solidFaceChain']),
       dict(rings=q['ringCount'],meridianComparisons=q['nonadjacentTests']))
assert len(data)==len({x['file']for x in data})==111
C=Counter((r['family'],r['cohort'])for r in data)
print(json.dumps(dict(parts=sorted(data,key=lambda r:(r['family'],r['version'],r['file'])),
    counts=[[*k,n]for k,n in sorted(C.items())],original=sum(r['cohort']=='original'for r in data),
    net=sum(r['cohort']=='net'for r in data),bodies=sum(r['bodies']for r in data),
    versions=sorted({r['version']for r in data})),sort_keys=True,separators=(',',':')))
