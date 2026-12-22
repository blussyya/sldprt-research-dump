import json
from pathlib import Path
import sys

r=json.loads(Path(sys.argv[1]).read_bytes())['rows']
A=[(h,i) for h,i,c,a,b,l,k,n,role in r if role=='Config-N-ResolvedFeatures'
   and (l,k)==('parameterDisplayTail.emptyCString','feature.name')]
assert len(A)==284 and len(set(A))==86
print(json.dumps({'rows':sorted(set(A))},separators=(',',':')))
