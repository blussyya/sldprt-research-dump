from pathlib import Path
import json
import sys

S,D=map(Path,sys.argv[1:])
scope=json.loads((S/'EXP2190/proof.json').read_bytes())
hh=sorted({r[k]['h'] for r in scope['pairs'] for k in ('a','b')})
assert len(scope['pairs'])==26 and len(hh)==24
b=(S/'EXP2231/read.cjs').read_text()
a=b.index('const kept=rows.filter'); z=b.index('const W=',a)
b=b[:a]+'const kept=rows.filter(q=>'+json.dumps(hh)+'.includes(q.h));\nassert.equal(kept.length,24);\n'+b[z:]
i=b.index(' function own(n){')
j=b.index('\n}\nassert.equal(W.size,0);',i)
print(b[:i]+(D/'points.inc').read_text()+b[j:],end='')
