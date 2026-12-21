from collections import Counter
import json
from pathlib import Path
import sys
out={}
for k,p in zip(('original','net'),sys.argv[1:],strict=True):
    source=json.loads(Path(p).read_text())
    counts=Counter(); audit=[]
    for r in source:
        counts.update(r['counts'])
        audit.append(r)
    out[k]={'counts':counts,'rows':audit}
print(json.dumps(out,separators=(',',':'),sort_keys=True))
