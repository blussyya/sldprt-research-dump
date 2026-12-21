from pathlib import Path
import subprocess
import sys

S,mode=Path(sys.argv[1]),sys.argv[2]
src=subprocess.check_output([sys.executable,'-B',S/'EXP1974/extend.py',S,mode],text=True)
start='function inspect(xt,g,t,proof){ return {curves:curves(xt,g,t,proof),blends:blends(xt,g,t,proof)}; }'
assert src.count(start)==1
body=Path(__file__).with_name('ranges.inc').read_text()
print(src.replace(start,body),end='')
