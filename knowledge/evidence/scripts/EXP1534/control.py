"""Supply the same seven proposed domain seeds to the earlier one-axis checks."""
from fractions import Fraction
from pathlib import Path
import json,sys

seen=0
for line in Path(sys.argv[1]).read_text().splitlines():
    x=json.loads(line)
    if 'raw' not in x:continue
    r=x['raw']; bounds=[]
    for k,m,p,n in zip(r['knots'],r['mult'],r['degree'],(r['nu'],r['nv'])):
        v=[x for t,l in zip(k,m)for x in [t]*l]
        bounds.append([v[p],v[n]])
    changed=False
    for P in x['seeds']:
        for i,(a,b) in enumerate(bounds):
            if P[i]<a or P[i]>b:
                P[i]=min(b,max(a,P[i]))
                changed=True
    if changed:
        seen+=1
        print(json.dumps(x,separators=(',',':')))
assert seen==7
