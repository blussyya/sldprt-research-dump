from collections import defaultdict
from pathlib import Path
import json,lzma,sys
S=Path(sys.argv[1])
F=json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']
D=defaultdict(list)
for r in F:D[r['h']].append(r)
assert len(F)==289 and len(D)==40
N={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(S/'EXP1670/scope.json.xz'))}
out=[]
for h,rows in sorted(D.items()):
    for r in sorted(rows,key=lambda q:(q['stream'],q['frame'])):
        n=N[r['h'],r['stream'],r['frame']]
        assert [n['start'],n['end']]==r['offsets'] and n['bytes']==r['bytes']
        out.append([r,n])
print(json.dumps(dict(files=len(D),frames=len(F),scopes=out),sort_keys=True,separators=(',',':')))
