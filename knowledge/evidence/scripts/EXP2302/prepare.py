from pathlib import Path
import subprocess,sys
S,D=map(Path,sys.argv[1:3])
head=(S/'EXP1776/inspect.inc').read_text().split(' const all=g.nodes.filter',1)[0]
finish=subprocess.check_output([sys.executable,'-B',str(D/'prepare.py'),str(S)],text=True)
end=finish.split('\nconst out=[];',1)[0]
assert end.rstrip().endswith('return {counts,rows};\n}')
print(head+end+'\n',end='')
