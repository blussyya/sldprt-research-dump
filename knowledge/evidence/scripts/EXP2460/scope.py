from collections import defaultdict, Counter
from pathlib import Path
import json,lzma,sys
S=Path(sys.argv[1])
F=json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']
D=defaultdict(set)
for r in F:D[r['h']].add(r['config'])
assert len(F)==289 and len(D)==40
files=[h for h,k in D.items()if len(k)>1]
assert len(files)==1 and files[0].startswith('d0d61cde')
N={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(S/'EXP1670/scope.json.xz'))}
out=[]
for r in F:
    if r['h'] not in files:continue
    n=N[r['h'],r['stream'],r['frame']]
    assert [n['start'],n['end']]==r['offsets'] and n['bytes']==r['bytes']
    out.append([r,n])
assert len(out)==6 and Counter(a['config']for a,_ in out)=={0:3,1:3}
print(json.dumps(dict(files=len(D),frames=len(F),sameFileMultiple=files,scopes=out),sort_keys=True,separators=(',',':')))
