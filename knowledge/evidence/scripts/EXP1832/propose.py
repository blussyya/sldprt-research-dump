from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,subprocess,sys
proof,root=map(Path,sys.argv[1:3])
base=root/'EXP1767'
frozen=json.load(lzma.open(base/'original-proof.json.xz'))
frames={(r['h'],r['stream'],r['frame'],r['expandedDigest']):r for r in frozen}
raw=subprocess.check_output([sys.executable,'-B',base/'propose.py',base/'original-proof.json.xz',root/'EXP1688/proof.json.xz'])
assert sha256(raw).hexdigest()==(base/'delta.sha256').read_text().strip()
previous={(h,i,j):[(a,b) for a,b,*_ in r] for h,i,j,r in json.loads(raw)}
res=json.load(open(root/'EXP1779/residual-proof.json'))
out=[];counts=Counter();by_code=defaultdict(Counter)
roles=('NURBS_CURVE.curve_form|u','CURVE_DATA.self_int|u')
for h,i,j,d,r in json.load(open(proof))['frames']:
    q=frames[h,i,j,d]
    existing=previous[h[:8],i,j]+[(a,b) for a,b,*_ in q['roles']]
    delta=[]
    for z in r:
        for n,(offset,value) in enumerate(z[3:5]):
            assert 0<=offset<q['bytes'] and all(not a<=offset<b for a,b in existing)
            counts[roles[n]]+=1
            by_code[str(q['code'])][roles[n]]+=1
            delta.append([offset,offset+1,['localNurbsCurve.curveFormStoredCodeU8','localCurveData.selfIntersectionStoredCodeU8'][n],
                          1832,'plain'])
    delta.sort()
    assert all(a[1]<=b[0] for a,b in zip(delta,delta[1:]))
    out.append([h,i,j,delta])
assert len(out)==48 and sum(counts.values())==8074
assert all(res['remainingByDeclaredField'][k]==n for k,n in counts.items())
assert all(res['remainingBySaveCode'][c][k]==n for c,t in by_code.items() for k,n in t.items())
print(json.dumps(out,separators=(',',':')))
