from pathlib import Path
import json
import sys

S,D=map(Path,sys.argv[1:])
ids=json.loads((D/'scope.json').read_text())
assert len(ids)==len(set(ids))==20
v=(S/'EXP2231/read.cjs').read_text()
a=v.index('const kept=rows.filter');b=v.index('const W=',a)
v=v[:a]+'const kept=rows.filter(q=>q.group==="original"&&'+json.dumps(ids)+'.includes(q.h));\nassert.equal(kept.length,20);\n'+v[b:]
a=v.index(' function own(n){'); b=v.index('\n}\nassert.equal(W.size,0);',a)
print(v[:a]+(D/'alias.inc').read_text()+v[b:],end='')
