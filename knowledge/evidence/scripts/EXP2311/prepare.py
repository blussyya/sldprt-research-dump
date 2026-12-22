from pathlib import Path
import subprocess,sys
S,D=map(Path,sys.argv[1:3])
head=(S/'EXP1776/inspect.inc').read_text().split(' const all=g.nodes.filter',1)[0]
body=subprocess.check_output([sys.executable,'-B',str(D/'prepare.py'),str(S)],text=True).split('\nconst out=[];',1)[0]
assert body.lstrip().startswith('const faces=') and body.rstrip().endswith('return {counts,found};\n}')
print(head+body+'\n',end='')
