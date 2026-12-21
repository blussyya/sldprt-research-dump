from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import json
import lzma
import sys

p=Path(sys.argv[1])
old=json.loads(lzma.decompress(b''.join(f.read_bytes() for f in sorted((p/'EXP1589').glob('proof.part??.xz')))))
cur=json.load(sys.stdin)
assert len(old)==len(cur)==1214
by=defaultdict(Counter)
sub=defaultdict(Counter)
reject=defaultdict(Counter)
examples={}
for a,b in zip(cur,old,strict=True):
    fields=('h','group','config','code','solidBodies','ambiguousBodies')
    assert [a[k] for k in fields]==[b[k] for k in fields]
    g=a['group']
    by[g].update(a['counts'])
    by[g].update({'sourceFiles':1, 'filesWithCheckedEdges':int(bool(a['counts'].get('checkedEdges')))})
    sub[g,a['code']].update(a['counts'])
    reject[g].update(a['rejected'])
    for k,w in a['witnesses'].items():
        key=g+':'+k
        if key not in examples or w[0]<examples[key][3][0]:
            examples[key]=[a['h'],a['config'],a['code'],w]
out=dict(counts=by,rejections=reject,subgroups=[[g,c,x] for (g,c),x in sorted(sub.items())],
         cases=examples,scopeDigest=sha256(json.dumps(cur,separators=(',',':'),sort_keys=True).encode()).hexdigest())
print(json.dumps(out,separators=(',',':'),sort_keys=True))

if len(sys.argv)==3:
    keys=('checkedEdges','exactEndpoint','excludedEndpoint','overlapEndpoint','pairOnlyExclusion','pairedExclusion')
    summary=[dict(h=r['h'],group=r['group'],config=r['config'],code=r['code'],
        counts={k:r['counts'].get(k,0) for k in keys}) for r in cur]
    with Path(sys.argv[2]).open('x') as dest:
        json.dump(summary,dest,separators=(',',':'),sort_keys=True)
        dest.write('\n')
