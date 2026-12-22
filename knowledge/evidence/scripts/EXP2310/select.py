from hashlib import sha256
from pathlib import Path
import json,sys
p=Path(sys.argv[1]).read_bytes()
assert sha256(p).hexdigest()=='c5b70e5cd9c793be95f41771cde7300a2da46ccfcdbaee839fb34a35be3dde5d'
S=Path(sys.argv[2])
r=json.loads(p);F={h:(c,i,d,s) for h,c,i,d,s,_ in r['frames']}
basis=[a for a in json.loads((S/'EXP2303/proof.json').read_bytes()) if a['carrier']['basisKind']=='SWEPT_SURF']
B=sorted(basis,key=lambda x:(x['edge'],x['fin']))
assert [x['edge'] for x in B]==[3030,3150,3153,3188,3199]
h=B[0]['h'];c,i,d,s=F[h]
assert c==16000 and all(x['h']==h and x['frame']==d and x['carrier']['offsetSurface']==1810
    and x['carrier']['basis']==1804 and x['carrier']['children']['section']==[1812,'B_CURVE'] for x in B)
q=[x for h0,c0,i0,d0,x in r['padded'] if (h0,c0,i0,d0)==(h,c,i,d)]
assert len(q)==5
print(json.dumps(dict(rows=[dict(h=h,code=c,config=i,digest=d,streamDigest=s,padded=q)],selected=B[:2]),separators=(',',':')))
