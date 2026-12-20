"""Map exactly the verified drafting-standard byte and recognized name."""
import json
from pathlib import Path
import sys

D=Path(sys.argv[1])
original=json.loads((D/'config-drafting-standard-original.json').read_text())
net=json.loads((D/'config-drafting-standard-net.json').read_text())
S=set(json.load(open(sys.argv[2])))
assert all(r['h'] not in S for r in net['rows'])
out=[]
for r in original['rows']:
    if not r['hit']:continue
    assert r['a']<=r['start']-4<r['start']<r['end']<=r['z']
    out.append([r['h'],r['i'],r['start']-4,r['start']-3,'draftingStandard.standardKindByte'])
    out.append([r['h'],r['i'],r['start'],r['end'],'draftingStandard.recognizedModifiedNameCString'])
print(json.dumps(sorted(out),separators=(',',':')))
