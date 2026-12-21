from pathlib import Path
import sys
s,a=(Path(x).read_text() for x in sys.argv[1:])
k='   return {loop:null,edge,peer:r.index,activeLoop:'
assert s.count(k)==1
print(s.replace(k,a+k.replace('{loop','{dummyAudit,loop')),end='')
