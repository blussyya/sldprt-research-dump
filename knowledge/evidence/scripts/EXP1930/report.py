from hashlib import file_digest
from pathlib import Path
import json,sys
mode=sys.argv[1]
raw,scope,pre=map(Path,sys.argv[2:])
R=json.load(raw.open())
S=json.load(scope.open())['rows']
windows={(h,c,i,a,z) for h,c,i,a,z in S}
assert len(windows)==len(S) and len(R)==len({(q['h'],q['i'],q['a']) for q in R})
assert all((q['h'],q['c'],q['i'],q['a'],q['z']) in windows for q in R)
if mode=='original':
    assert len(windows)==114 and sum(z-a for h,c,i,a,z in S)==40001
    inputs={1908:'e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f',
            1921:'3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567'}
    for n,hsh in inputs.items():
        p=pre/f'EXP{n}'/'delta.json'
        with p.open('rb') as f:assert file_digest(f,'sha256').hexdigest()==hsh
        for d,i,key,r in json.load(p.open()):
            assert key is None
            for h,c,j,a,z in windows:
                if h[:8]==d and i==j:assert all(z<=x or a>=y for x,y,*_ in r)
def count(key,mode):
    return [sum(any(v[2][mode][i] for v in q.get(key,[])) for q in R) for i in range(3)]
summary=dict(windows=len(S),bytes=sum(z-a for h,c,i,a,z in S),pairs=len(R),
             files=len({q['h'] for q in R}),streams=len({(q['h'],q['i']) for q in R}),
             codes=sorted({q['c'] for q in R}),rawGuard=sum(q['localLink'] for q in R),
             documentZero=sum(q['documentZero'] for q in R),states=sum(q.get('states',0) for q in R),
             readablePairs=sum(q.get('states',0)>0 for q in R),namedPairs=sum(q.get('namedStates',0)>0 for q in R),
             keyMatchedStates=sum(q.get('namedStates',0) for q in R),
             namedMembership=count('named','member'),namedComplete=count('named','exact'),
             broadMembership=count('broad','member'),broadComplete=count('broad','exact'),
             partial=[sum(q.get('partial',[False,False])[i] for q in R) for i in range(2)],
             numericControls=[sum(q.get('shiftControls',{}).get(str(i),0)>0 for q in R) for i in (-2,-1,1,2)],
             displacedControls=[sum(q.get('positionControls',[0]*4)[i]>0 for q in R) for i in range(4)],
             positiveControls=sum(q.get('positiveControls',0) for q in R))
print(json.dumps(summary,sort_keys=True,separators=(',',':')))
