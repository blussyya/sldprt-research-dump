from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1]); proof=json.loads(lzma.decompress(p.read_bytes()))
out=set()
for group in proof:
    for row in group['scopes']:
        for a,_,known,grammar,same in row['earlierNull']:
            if known:continue
            assert grammar and not same
            out.add((group['h'],group['i'],group['code'],a+2,a+2+row['z']-row['a']))
assert len(out)==26
print(json.dumps(dict(rows=sorted(out)),separators=(',',':')))
