"""Keep source bore poses local for display comparisons."""
from collections import defaultdict
import json
import math
import sys

pos, dia, proof = sys.argv[1:]
poses = defaultdict(set)
sizes = defaultdict(set)
for q in json.load(open(pos))['rows']:
    x = next((t for t in q['samples'] if t[0]==q['word']),None)
    n = tuple(q['normal'])
    if x is not None and abs(math.hypot(*n)-1.)<=1e-12:
        poses[q['file'],q['stream'],q['nameAt']].add((tuple(x[3]),n))
for h,i,c,o,at,kind,role,child,name,p,v,obs,agrees,face in json.load(open(dia))['rows']:
    if agrees and not role.startswith('nearCountersink'):
        sizes[h,i,at,face,role].add(v/2)
out=[]
for q in json.load(open(proof))['rows']:
    h,i,at,face,role=(q[k]for k in ('h','i','at','face','role'))
    candidates = poses[h,i,at]
    rr = sizes[h,i,at,face,role]
    if len(candidates)==1 and len(rr)==1:
        (center,normal),=candidates
        r,=rr
        out.append(dict(q,center=center,normal=normal,radius=r))
print(json.dumps(out,separators=(',',':')))
