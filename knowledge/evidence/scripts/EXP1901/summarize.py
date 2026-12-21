"""Keep the ranked gap families without duplicating the full static atlas."""
from hashlib import sha256
from pathlib import Path
import json, sys
raw=Path(sys.argv[1]).read_bytes()
data=json.loads(raw)
n=sum(x[4]-x[3] for x in data['rows'])
assert n==3725338
assert data['grouped'][0][:4]==[45657,284,'parameterDisplayTail.emptyCString','feature.name']
short=json.load(open(sys.argv[2]))
counts={}
for width, expected, copies in [(170,94,11),(194,61,0),(162,53,0)]:
    a=short['stats'][str(width)]
    assert a['bounded']==expected and a['any exact earlier bounded literal body']==copies
    assert not a['wrong slot copy hits']
    counts[str(width)]=dict(rows=expected,copies=copies,priorCandidates=a['earlier literal ranges considered'])
assert len(short['scopes'])==284 and not any(x[6] for x in short['scopes'])
streams=json.load(open(sys.argv[3]))
assert len(streams)==86 and len({r[0] for r in streams})==51
print(json.dumps(dict(outsideBytes=n,gapCount=len(data['rows']),familyCount=len(data['grouped']),
    censusSHA256=sha256(raw).hexdigest(),top=data['grouped'][:32],fencedCandidates=counts,
    streamCount=len(streams)),sort_keys=True,separators=(',',':')))
