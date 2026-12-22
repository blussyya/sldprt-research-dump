from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
import lzma
import sys

S=Path(sys.argv[1]); ref=Path(sys.argv[2])
raw=ref.read_bytes()
assert sha256(raw).hexdigest()=='b81916ab419fe949e02d99c2504e4b08be262adb6cef3a5358bb579969c39e81'
known=json.loads(raw)['cohort']['original']
a=json.load(sys.stdin); c=Counter()
old={r['h']:r for r in json.load(lzma.open(S/'EXP2412/proof.json.xz'))}
extra=[]
for r in a:
    final=old[r['h']]
    assert all(r[k]==final[k] for k in ('code','cfg','stream','expandedDigest'))
    c.update(r['counts'])
    for z in r['bad']:
        assert r['h'].startswith('0739c559') and r['code']==8000 and r['cfg']==0
        extra.append(z)
assert len(a)==known['filesWithLiteralNullEdgeCarrier']==20
assert c['edges']==known['counts']['EDGE.curve=null']==966
assert c['same address']==1930 and len(extra)==2
assert sorted(z['edge'] for z in extra)==[6728,9843]
print(json.dumps({'total':c,'distinctAliases':len(extra),'files':a},sort_keys=True,separators=(',',':')))
