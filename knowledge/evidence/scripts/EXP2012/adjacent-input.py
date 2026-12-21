from collections import defaultdict
from pathlib import Path
import json,sys
a=json.loads(Path(sys.argv[1]).read_bytes())
D=defaultdict(list)
for r in a["rows"]:D[r["h"],r["i"]].append(r)
for L in D.values():
    for i,r in enumerate(L):
        r["neighbors"]=[(L[j]["atom"],L[j]["face"],k)
         for k in (-3,-2,-1,1,2,3)for j in (i+k,)
         if 0<=j<len(L) and L[j]["atom"]==r["atom"] and abs(L[j]["a"]-r["a"])<2000]
print(json.dumps(a,sort_keys=True,separators=(",",":")))
