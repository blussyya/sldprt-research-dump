from pathlib import Path
import subprocess,sys
s,a,b=map(Path,sys.argv[1:]);d=Path(__file__).parent
src=subprocess.check_output([sys.executable,'-B',str(b/'inject.py'),str(s),str(a)],text=True)
src=src.replace('const found=[];', (d/'face.inc').read_text()+'\nconst found=[];')
target='return {rim:checkRim(w.xt,g,N,b),geometry:'
assert src.count(target)==1
print(src.replace(target,'return {oppositeFace:opposite(w.xt,g,N,b),rim:checkRim(w.xt,g,N,b),geometry:'),end='')
