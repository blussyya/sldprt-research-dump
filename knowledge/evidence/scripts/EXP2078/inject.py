from pathlib import Path
import subprocess,sys
s,d=map(Path,sys.argv[1:])
b=subprocess.check_output([sys.executable,'-B',str(s/'EXP1875/make.py'),str(s),str(s/'EXP1843')],text=True)
j=b.index('const reports=[];')
print(b[:j]);print((s/'EXP1972/whole.inc').read_text().split(' assert(top.regions===2')[0]);print((d/'whole.inc').read_text());print((d/'selected.inc').read_text())
