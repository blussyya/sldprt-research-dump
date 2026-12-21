from pathlib import Path
import subprocess,sys
s,a,b,c=map(Path,sys.argv[1:]);d=Path(__file__).parent
src=subprocess.check_output([sys.executable,'-B',str(c/'inject.py'),str(s),str(a),str(b)],text=True)
src=src.replace('const found=[];', (d/'plane.inc').read_text()+'\nconst found=[];')
target='return {oppositeFace:opposite(w.xt,g,N,b),rim:'
assert src.count(target)==1
print(src.replace(target,'return {planeCells:planeCells(w.xt,g,N),oppositeFace:opposite(w.xt,g,N,b),rim:'),end='')
