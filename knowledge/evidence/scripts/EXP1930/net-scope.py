from collections import Counter,defaultdict
import json,sys
S,R=map(__import__('pathlib').Path,sys.argv[1:])
rows=json.load(open(S/'EXP1908/net-proof.json'))['rows']
options=defaultdict(Counter)
out=[]
for q in rows:
    h,i,c,_,a,z=q[:6]
    assert q[9] is not None
    if not (R/(h+'.sldprt')).is_file():continue
    options[c][h]+=1
    out.append((h,c,i,a,z))
keep={h for opts in options.values() for h in sorted(opts,key=lambda h:(-opts[h],h))[:2]}
out=sorted(set(q for q in out if q[0] in keep))
assert out
print(json.dumps(dict(rows=out),separators=(',',':')))
