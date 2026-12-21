"""Reopen exactly the two selected independent Net fixture keys."""
from pathlib import Path
import json,lzma,sys
p,files,out=map(Path,sys.argv[1:])
proof=json.load(lzma.open(p/'EXP1795/proof-v.json.xz'))
def hit(row):
    return any(len(e[3])==2 and all(u[6]=='PLANE' for u in e[3]) for e in row['edges'])
targets={q['h'] for q in proof if hit(q)}
assert {x[:8] for x in targets}=={'cfc0b4f6','f137df5a'}
for h in sorted(targets):
    paths=list(files.rglob(h+'.sldprt'))
    assert len(paths)==1
    (out/(h+'.sldprt')).symlink_to(paths[0].resolve())
roster=json.load(lzma.open(p/'EXP1448/checked.json.xz'))
roster['rows']=[q for q in roster['rows'] if q['group']=='net' and q['h'] in targets]
assert len(roster['rows'])==2
print(json.dumps(roster,separators=(',',':')))
