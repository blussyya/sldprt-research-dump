from hashlib import sha256
from pathlib import Path
import json,sys

p=Path(sys.argv[1]).read_bytes()
assert sha256(p).hexdigest()=='439de8b1e97bd9faa44ffc61a70f2d584d117df53025e84e8c6205dcaed9a681'
w={(r['h'],c['edge']):(r['expanded'],r['surface'],c['fin'],c['peer'])
   for r in json.loads(p)['rows'] for c in r['candidates'] if c.get('savedTrimExact')==[True,True]}
assert len(w)==4
R=[]
for r in json.load(sys.stdin):
    for c in r['candidates']:
        k=r['h'],c['edge']
        if k not in w:continue
        assert w.pop(k)==(r['expanded'],r['surface'],c['fin'],c['peer'])
        R.append(dict(h=r['h'],code=r['code'],digest=r['expanded'],edge=c['edge'],fin=c['fin'],surface=r['surface'],peer=c['peerInfo']))
assert not w
print(json.dumps(sorted(R,key=lambda r:(r['h'],r['edge'])),sort_keys=True,separators=(',',':')))
