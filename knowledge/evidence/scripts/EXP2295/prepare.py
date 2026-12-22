from pathlib import Path
import sys

S,T=map(Path,sys.argv[1:3])
src=(S/'EXP1776/inspect.inc').read_text()
head=src[:src.index(' const all=g.nodes.filter')]
assert head.startswith('function inspect')
end=(S/'EXP2271/finish.inc').read_text().split('\nconst out=[];',1)[0]
assert end.rstrip().endswith('return {counts,rows};\n}')
(T/'inspect.inc').write_text(head+end+'\n')
