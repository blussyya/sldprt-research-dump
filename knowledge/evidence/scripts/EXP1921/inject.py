from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
needle='orientationDot:dot(actual[1],t[3])'
assert s.count(needle)==1
s=s.replace(needle, needle+
''' ,oppositeComponentsExact:actual[1].every((x,j)=>x===-t[4][j]),
      oppositeBitExact:actual[1].every((x,j)=>Object.is(x,-t[4][j]))''')
print(s,end='')
