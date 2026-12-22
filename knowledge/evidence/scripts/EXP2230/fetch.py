"""Fetch only the three pinned public CAD controls and verify complete digests."""
from pathlib import Path
from hashlib import sha256
import json,sys,urllib.request

manifest=json.load(open(sys.argv[1]))
target=Path(sys.argv[2])
target.mkdir(parents=True,exist_ok=True)
def read(url,limit):
    with urllib.request.urlopen(url,timeout=30) as f:
        data=f.read(limit+1)
        assert len(data)<=limit
        return data
base=manifest['licenseUrl'].removesuffix('LICENSE')
assert b'MIT' in read(manifest['licenseUrl'],10000)
assert b'Models and documentation are under' in read(base+'README.md',1000000)
for q in manifest['controls']:
    assert q['url'].startswith(base) and Path(q['file']).name==q['file']
    b=read(q['url'],q['size'])
    assert len(b)==q['size'] and sha256(b).hexdigest()==q['sha256']
    (target/q['file']).write_bytes(b)
