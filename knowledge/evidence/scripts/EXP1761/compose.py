"""Extend the checked EXP1756 replay without changing its inputs."""
from pathlib import Path
import sys
base,addon=(Path(p).read_text() for p in sys.argv[1:])
anchor='\nout=[]\nfor j in json.load(sys.stdin):'
assert base.count(anchor)==1
key="out.append({'sign':sg,"
assert base.count(key)==1
print(base.replace(anchor,'\n'+addon+anchor).replace(key,key+"'factorization':factor(s,(u,v),o,n) if not sg else None,"))
