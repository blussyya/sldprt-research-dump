from pathlib import Path
import sys
s,d=map(Path,sys.argv[1:])
p=(s/'EXP1941/native.cjs').read_text()
a=p[:p.index('function names')]
b=p[p.index('for(const rel'):p.index(' for(const i of new Set')]
b=b.replace('names(nodes)','collect(nodes)')
q=(s/'EXP2034/native.cjs').read_text()
owner=q[q.index('function whichBody'):q.index('function names')]
print(a+owner+(d/'native.inc').read_text()+b+(d/'finish.inc').read_text(),end='')
