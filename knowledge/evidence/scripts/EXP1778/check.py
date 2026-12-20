"""Assign only independently witnessed support pairs, not the other column pair."""
from collections import Counter,defaultdict
from contextlib import redirect_stdout,redirect_stderr
from hashlib import sha256
from pathlib import Path
import io
import json
import runpy
import sys

root,earlier,*args=map(Path,sys.argv[1:])
old=root/'EXP1774'
sha=(old/'delta.sha256').read_text().strip()
source=earlier.read_bytes()
assert sha256(source).hexdigest()==sha
prevout,prevnote=io.StringIO(),io.StringIO()
argv=sys.argv
sys.argv=[str(old/'check.py'),str(root),*map(str,args)]
with redirect_stdout(prevout),redirect_stderr(prevnote):
    state=runpy.run_path(str(old/'check.py'),run_name='__main__')
sys.argv=argv
assert prevout.getvalue().encode()==source
assert prevnote.getvalue().encode()==(old/'proof.json').read_bytes()
known=defaultdict(set)
for h,i,j,spans in json.loads(source):
    for a,z,label,code,before in spans:
        assert z==a+8 and code==1774 and before=='plain'
        known[h,i,j].add(a)
frames=state['frames']
witness=state['witness']
prior=state['old']
C=Counter()
types=Counter()
evidence=[]
out=[]
for k,(_, records) in sorted(frames.items()):
    v=[]
    for r in records:
        identity=k+(r['curve'],)
        if r['uvType']!=4 or r['extraTupleCount']!=0:
            continue
        a,z=r['dataRange']
        assert z-a==32*r['sampleCount']
        for slot,(_,kind) in enumerate(r['surfaceOrder']):
            cols={2*slot,2*slot+1}
            items=[(i,[[c,ns[c]] for c in sorted(cols)]) for i,ns in sorted(witness[identity].items()) if cols<=ns.keys()]
            if not items:
                continue
            cnt=0
            for pos in range(a,z,8):
                col=(pos-a)//8%4
                if col not in cols:
                    continue
                if pos in prior[identity] or pos in known[k]:
                    C['preserved']+=1
                    continue
                v.append([pos,pos+8,f'intersectionData.sampledSupport{slot}Component{col%2}BE64',1778,'plain'])
                cnt+=1
            if cnt:
                evidence.append([*k,r['curve'],r['chart'],r['data'],slot,kind,r['sampleCount'],items,cnt])
                C['added']+=cnt
                types[kind]+=8*cnt
    if v:
        v.sort()
        assert all(p[1]<=q[0] for p,q in zip(v,v[1:]))
        out.append([*k,v])
assert C['added']==2669 and len(evidence)==37
assert types==dict(CYLINDER=19080,TORUS=1504,PLANE=392,CONE=376)
raw=(json.dumps(out,separators=(',',':'))+'\n').encode()
sys.stdout.buffer.write(raw)
print(json.dumps({'counts':dict(C),'types':dict(types),'precedingWholeRowDeltaSHA256':sha,
                  'records':evidence,'deltaSHA256':sha256(raw).hexdigest()},
                 separators=(',',':'),sort_keys=True),file=sys.stderr)
