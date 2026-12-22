from pathlib import Path
import json
import sys

S,D=map(Path,sys.argv[1:])
ids=json.loads((D/'scope.json').read_bytes())
assert len(ids)==len(set(ids))==26
v=(S/'EXP2231/read.cjs').read_text()
a=v.index('const kept=rows.filter'); b=v.index('const W=',a)
v=v[:a]+'const kept=rows.filter(q=>'+json.dumps(ids)+'.includes(q.h));\nassert.equal(kept.length,26);\n'+v[b:]
a=v.index(' function own(n){'); b=v.index('\n}\nassert.equal(W.size,0);',a)
print(v[:a]+(D/'fields.inc').read_text()+v[b:],end='')
