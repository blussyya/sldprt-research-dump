from collections import defaultdict
from hashlib import file_digest
import json,lzma,sys
from pathlib import Path
s,mode,p=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
def load(f):return json.load(lzma.open(f,'rt'))
if mode=='original':
    with p.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
    rows=[(h,c,i,a,z) for h,i,c,a,z,l,r,n in json.load(p.open())['rows'] if (l,r)==('checkedCopiedName.nativeWord7','parameterRelease.savedRelease')]
    assert len(rows)==122 and sum(z-a for h,c,i,a,z in rows)==41044
else:
    releases=defaultdict(set)
    for q in load(s/'EXP1220/net-release-prefixes.json.xz')['rows']:
        releases[q['file'],q['stream']].add(q['a'])
    paths=set(x.stem for x in p.glob('*.sldprt'))
    paired=json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((s/'EXP1570').glob('net-pairs.part*.xz')))))['rows']
    rows=[]
    for r in paired:
        h,c,i=r['h'],r['c'],r['i']
        if h not in paths:continue
        x,y,*_=r['candidates'][0]
        z=[y+32+k for k in (169,173) if y+32+k in releases[h[:8],i]]
        if len(z)==1:rows.append((h,c,i,x-24,z[0]))
    rows=sorted(set(rows))
print(json.dumps(dict(rows=rows),separators=(',',':')))
