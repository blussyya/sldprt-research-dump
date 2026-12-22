from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

s=Path(sys.argv[1])
contract=lzma.decompress(Path(sys.argv[2]).read_bytes())
assert sha256(contract).hexdigest()=='3c4efa65dff708e2948e6d8ce652af6fcd5676fb7e3186c44af0202ac38bc848'
domains=json.loads(contract)
source=lzma.decompress((s/'EXP2412/proof.json.xz').read_bytes())
primary={r['h']:r for r in json.loads(source) if r['group']=='original'}
buckets=defaultdict(lambda: defaultdict(list))
for r in domains['rows']:
    if r['group']!='original' or r['state']!='compared':
        continue
    if any(u['extendedDiffers'] or u['missing'] or any(pos!='interior' for pairs in u['positions'].values() for pos,_ in pairs) for u in r['axes']):
        continue
    b=primary[r['h']]
    buckets[b['code']][r['h']].append(r)
out=[]
for code,files in sorted(buckets.items()):
    for h in sorted(files)[:3]:
        r=min(files[h],key=lambda r:(r['edge'],r['fin']))
        out.append({**r,**{k:primary[h][k] for k in ('code','cfg','stream','expandedDigest')},'candidateFilesForCode':len(files)})
assert out
print(json.dumps(out,sort_keys=True,separators=(',',':')))
