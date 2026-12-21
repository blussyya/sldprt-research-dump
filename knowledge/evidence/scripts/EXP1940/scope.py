from hashlib import sha256
import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1])
base=Path(sys.argv[2]).read_bytes();assert sha256(base).hexdigest()=='ce2167292e30d2306cf07000671b609f6de89e6e776716666ce26d04bcb96f34'
obj=json.loads(base); obj['targets']=[r for r in obj['targets'] if r[0]=='5f8e9db3' and r[3] in (76,92,122) and r[-1]=='peer']
frames={(x['h'],x['stream'],x['frame']):x for x in json.load(lzma.open(p/'EXP1689/proof.json.xz'))['frames']}
cr={}
for h,i,j,c,z,d,b,s,row,a,e,tag,ties,n,sd,ed in json.load(lzma.open(p/'EXP1745/proof.json.xz'))['rows']:
    assert tag=='rounded' and not ties
    f=frames[h,i,j];r=next(q for q in f['records'] if q['curve']==c)
    assert (sd,ed)==(f['streamDigest'],f['expandedDigest']) and r['uvType']==4 and r['extraTupleCount']==0
    assert (z,d)==(r['chart'],r['data']) and r['surfaceOrder'][s]==[b,'B_SURFACE']
    key=h[:8],i,j,c
    data=cr.setdefault(key,[z,d,r['surfaceOrder'],*r['dataRange'],r['sampleCount'],sd,ed,{}])
    data[-1].setdefault(s,[]).append(row)
assert sum(len(v) for r in cr.values() for v in r[-1].values())==39
assert not set(cr)&{tuple(r[:4]) for r in obj['targets']}
for k,r in sorted(cr.items()):
    obj['targets'].append([*k,*r[:-1],sorted(r[-1]),'control'])
obj['controlRows']=[[*k,s,sorted(q)] for k,r in cr.items() for s,q in sorted(r[-1].items())]
print(json.dumps(obj,sort_keys=True,separators=(',',':')))
