from pathlib import Path
import subprocess
import sys

source,mode=Path(sys.argv[1]),sys.argv[2]
s=subprocess.check_output(['python',str(source/'EXP1974/extend.py'),str(source),mode],text=True)
start='function inspect(xt,g,t,proof){ return {curves:curves(xt,g,t,proof),blends:blends(xt,g,t,proof)}; }'
assert s.count(start)==1
print(s.replace(start,Path(sys.argv[3]).read_text()),end='')
