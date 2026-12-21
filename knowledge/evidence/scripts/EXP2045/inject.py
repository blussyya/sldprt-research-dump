from pathlib import Path
import subprocess,sys
s,d=map(Path,sys.argv[1:])
b=subprocess.check_output([sys.executable,'-B',str(s/'EXP1875/make.py'),str(s),str(s/'EXP1843')],text=True)
print(b[:b.index('const reports=[];')])
c=(s/'EXP1972/whole.inc').read_text()
j=c.index(' assert(top.regions===2')
print(c[:j])
print((d/'whole-tail.inc').read_text())
print((d/'selected.inc').read_text())
