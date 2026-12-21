"""Install the narrow inspector in the pinned ordinary archive reader."""
from pathlib import Path
import json,sys

S,D=map(Path,sys.argv[1:])
template=(S/'EXP1730/read.cjs').read_text()
prior=(S/'EXP1805/inspect.inc').read_text()
helpers=prior[prior.index(' const N='):prior.index(' const supports=')]
start=template.index('function inspect(xt,g,t,proof){')
end=template.index('let oleLib;',start)
code=template[:start]+(D/'inspect.inc').read_text().replace(' /* HELPERS */',helpers)+template[end:]
scope={(r['h'],r['stream'],r['frame'])for r in json.loads((D/'scope.json').read_bytes())}
assert len(scope)==3
a='for(const q of JSON.parse(fs.readFileSync(SC)))targets.set(q.h,[...(targets.get(q.h)??[]),q]);'
assert code.count(a)==1
code=code.replace(a,a.replace(')targets',')if(new Set(JSON.parse(fs.readFileSync(process.env.PICK)).map(r=>key(r.h,r.stream,r.frame))).has(key(q.h,q.stream,q.frame)))targets'))
assert code.count('counts.verifiedFrames===289')==1
print(code.replace('counts.verifiedFrames===289','counts.verifiedFrames===3'),end='')
