from pathlib import Path
import subprocess
import sys

S,D=map(Path,sys.argv[1:3]); mode=sys.argv[3]
part=(D/'inspect.inc').read_text()
if mode=='optional':
    a=(S/'EXP1776/inspect.inc').read_text().split(' const all=g.nodes.filter',1)[0]
    print(a+part,end='')
else:
    b=subprocess.check_output([sys.executable,'-B',str(S/'EXP2271/make.py'),str(S)],text=True)
    footer=(S/'EXP2271/finish.inc').read_text().split('\nconst out=[];',1)[1]
    print(b+part+'\nconst out=[];'+footer,end='')
