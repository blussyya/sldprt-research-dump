import json
import sys
from pathlib import Path
old={(q['h'],q['edge']):q for q in json.loads(Path(sys.argv[1]).read_bytes())}
frames={q['h']:q for q in json.loads(Path(sys.argv[2]).read_bytes())}
out=[]
for r in json.load(sys.stdin):
    h=r['h']; assert r['status']=='complete' and not r['littleEndian']
    assert all(v==r[k] for k,v in frames.pop(h).items())
    for t in r['rows']:
        if not t.get('planeTests'):continue
        q=old.pop((h,t['edge']))
        assert t['planeTests']==q['referenced'] and t['actualPlaneTests']==q['actual']
        assert t['actualFinPointMatches']==q['ownedPoints'] and t['reciprocalOwnedTrimXYZMatches']==q['ownedTrimReferences']
        out.append(t|{k:r[k] for k in ('h','code','config','digest','streamDigest','schema','littleEndian')})
assert not old and not frames and len(out)==13
print(json.dumps(out,sort_keys=True,separators=(',',':')))
