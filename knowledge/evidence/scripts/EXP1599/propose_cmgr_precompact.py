"""Place only the verified low release bytes in the current exact outside gaps."""
import json
from pathlib import Path
import sys

D=Path(sys.argv[1])
scope={(h,i,a):(code,z)for h,code,i,a,z in json.loads((D/'cmgr-precompact-gaps.json').read_text())['rows']}
rows=json.loads((D/'cmgr-precompact-original.json').read_text())['rows']
out=[]
for r in rows:
    c,z=scope.pop((r['h'],r['i'],r['start']))
    a=r['vAt']
    assert r['c']==c and r['start']<=a<a+2<=z
    assert r['stampAt']==r['start']-156 and r['ownSource']
    assert r['current'] and r['hit'] and not r['shifted']
    out.append([r['h'],r['i'],a,a+2,'cmgrPrecompact.savedReleaseLowLE16'])
assert not scope and len(out)==100
print(json.dumps(out,separators=(',',':')))
