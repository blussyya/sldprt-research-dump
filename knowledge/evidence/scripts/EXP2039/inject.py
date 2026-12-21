from pathlib import Path
from subprocess import check_output
import sys
s=Path(sys.argv[1]);d=Path(__file__).resolve().parent
raw=check_output([sys.executable,'-B',str(s/'EXP1981/inject.py'),str(s/'EXP1977/inspect.inc')],text=True)
a=raw.index('    const width=[3,4]')
b=raw.index('\n }\n for(const n of g.nodes){',a)
raw=raw[:a]+'    if(code!==2)return null;\n'+(d/'capture.inc').read_text()+raw[b:]
print(raw,end='')
