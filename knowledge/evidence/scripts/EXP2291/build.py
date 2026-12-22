from pathlib import Path
import sys

s,d=map(Path,sys.argv[1:])
x=(s/'EXP1913/native.cjs').read_text()
a=x[x.index('for(const f of fs.readdirSync'):x.index(' for(const [i,s] of groups)')]
prefix=x[:x.index('function names')]
y=(s/'EXP2034/native.cjs').read_text()
owner=y[y.index('function whichBody'):y.index('function names')]
print(prefix+owner+(d/'body.inc').read_text()+a+(d/'compare.inc').read_text())
