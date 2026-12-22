from pathlib import Path
import sys
s=Path(sys.argv[1])
p=(s/'EXP1744/read-net.cjs').read_text()
q=(s/'EXP1776/inspect.inc').read_text()
print(p[:p.index('function extract')]+q[:q.index(' const all=g.nodes.filter')],end='')
