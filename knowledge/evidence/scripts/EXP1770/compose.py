"""Extend the EXP1761 scoped replay with the two FIN distance checks."""
from pathlib import Path
import sys

base,addon=(Path(p).read_text() for p in sys.argv[1:])
anchor='\nout=[]\nfor j in json.load(sys.stdin):'
key="out.append({'sign':sg,"
assert base.count(anchor)==base.count(key)==1
print(base.replace(anchor,'\n'+addon+anchor).replace(key,key+
      "'finiteTraceDistance':trace_distance(s,v,j['fin']) if j['edge']==5848 and not sg else None,"))
