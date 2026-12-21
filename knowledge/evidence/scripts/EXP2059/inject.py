from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
assert s.count('clamped,matchingSectionEnds:')==1
s=s.replace('clamped,matchingSectionEnds:', '''clamped,
      scratch: !candidateEnds.length&&!separation.length ?
        {knots:b.ext.map(String),projected:cp.map(v=>cross(v,A).map(String))} : null,
      matchingSectionEnds:''')
print(s,end='')
