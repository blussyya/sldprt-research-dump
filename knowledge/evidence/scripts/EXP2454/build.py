from pathlib import Path
import sys

S,D=map(Path,sys.argv[1:]); p=(S/'EXP2231/read.cjs').read_text()
a=p.index('const kept=rows.filter');z=p.index('const W=',a)
p=p[:a]+'const kept=rows;\n'+p[z:]
a=p.index(' function own(n){');z=p.index('\n}\nassert.equal(W.size,0);',a)
p=p[:a]+(D/'inspect.inc').read_text()+p[z:]
print(p,end='')
