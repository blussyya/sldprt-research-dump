from pathlib import Path
from hashlib import sha256
import base64
import json
import lzma
import struct
import sys

s=Path(sys.argv[1])
sys.path[:0]=[str(s/f'EXP{n}') for n in (170,203,210)]
from names import candidates,features_tag
from feature_nodes import body,clock
from header_logs import read,declare

r=json.load(sys.stdin)
h,c=r['h'],r['code']
assert h.startswith('4df87793') and c==10000
prior,=[x for x in json.load(lzma.open(s/'EXP2048/census.json.xz'))['rows'] if x['h']==h]
part,=[v for k,v in r['digests'].items() if k.lower().endswith('-partition')]
local,=[v for k,v in r['digests'].items() if k.lower().endswith('/localbodies')]
assert prior['primaryDigest']==part and prior['localDigest']==local
cfg,=[x for x in json.load(lzma.open(s/'EXP2086/original.json.xz'))['rows'] if x[0]==h]
assert len(cfg[8])==1 and cfg[8][0][0]==0 and cfg[7]==[[0],None]
m=r['local']
b=m['body']
assert len(prior['local'])==1
native,=prior['local'][0]['scope']['bodies']
assert (b['ptr'],b['type'],b['member'],b['atom'],b['modifier'],b['faces'])==(native['id'],native['kind'],native['member'],native['atom'],native['modifier'],native['faceCount'])==(1,'solid',1,101,17,4)
data={k:base64.b64decode(v[2]) for k,v in r['docs'].items()}
for k,v in data.items():assert sha256(v).hexdigest()==r['docs'][k][1]
f=data['Config-0-ResolvedFeatures'];hh=data['Header2']
assert cfg[3]==r['docs']['Header2'][1] and cfg[8][0][3]==r['docs']['config-0'][1]
i=b['modifier'];fr=sorted(candidates(f,features_tag(f)))
a,z,i,n=[x for x in fr if x[2]==i][0]
assert sum(x[2]==i for x in fr)==1
next_boundary=min((q for q,e,u,t in fr if q>a),default=len(f))
d=declare('moBaseBody_c');p=a-len(d)
assert f[p:a]==d
q,t0,t1,end,k=body(f,z,next_boundary,c)[0]
ts=t1+46; stamp=clock(f,ts)
_,_,logs,_=read(hh,c)
owner,=[ls for u,n0,ls in logs if u==i and n0==n]
ha,_,_,_,saved,what=owner[0]
assert len(owner)==1 and owner[0][1]==0 and what=='Created' and saved==stamp
faces={(a,name) for a,name in m['faces']}
assert len(faces)==4
A=m['attrs'];assert len(A)==4 and {a for a,_,_ in A}=={a for a,_ in faces}
assert all(len(x)==7 and (x[1],x[2])==(i,stamp) for _,_,x in A)
id_clocks=[clock(f,ts+k) for k in (-4,-2,2,4)] + [clock(f,ts,True)]
assert stamp not in id_clocks
other_second_only=sum(any(ss[4]==stamp for ss in vs) for u,n0,vs in logs if u!=i)
proof=dict(h=h,code=c,configuration=0,sourceStreamDigests=r['digests'],
           rf=dict(stream=r['docs']['Config-0-ResolvedFeatures'][0],digest=r['docs']['Config-0-ResolvedFeatures'][1],
                   literalClass='moBaseBody_c',classAt=p,featureAt=a,featureEnd=z,featureId=i,
                   secondAt=ts,exactHeaderLog=True,headerLogAt=ha,shiftedOrFlippedSecondMatches=0,
                   otherFeatureLogsWithSameSecond=other_second_only),
           local=dict(body=b['ptr'],atom=b['atom'],member=b['member'],modifier=i,
                      exactFaceNames=[[a,attr] for a,attr,_ in sorted(A)]),
           standaloneActiveFlag=False,finiteGeometryChecked=False)
print(json.dumps(proof,sort_keys=True,separators=(',',':')))
