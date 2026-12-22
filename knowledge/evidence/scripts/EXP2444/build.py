from pathlib import Path
import sys

S,D=map(Path,sys.argv[1:])
b=(S/'EXP2231/read.cjs').read_text()
a=b.index('const kept=rows.filter');z=b.index('const W=',a)
b=b[:a]+'const kept=rows;\n'+b[z:]
i=b.index(' function own(n){')
j=b.index('\n}\nassert.equal(W.size,0);',i)
b=b[:i]+(D/'inspect.inc').read_text()+b[j:]
print(b,end='')
