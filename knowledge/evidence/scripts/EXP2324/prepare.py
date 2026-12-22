"""Choose the fixed Original intersection before testing any modifier equality."""
import json
import lzma
from pathlib import Path
import subprocess
import sys

S,T=map(Path,sys.argv[1:])
subprocess.run([sys.executable,'-B',str(S/'EXP2201/prepare.py'),str(S),str(T)],check=True)
q=json.load(lzma.open(S/'EXP2048/census.json.xz'))
g={r['file'] for r in json.load(lzma.open(S/'EXP1110/original-rosters.json.xz'))['rows']}
target={r['h'] for r in q['rows'] if r['h'] in g and r['group']=='original' and r['local']}
assert len(target)==28
base=json.load(lzma.open(S/'EXP1448/checked.json.xz'))
rows=[r for r in base['rows'] if r['h'] in target]
assert len(rows)==len(target) and all(r['sel']['selected']==0 for r in rows)
(T/'scope').write_text(json.dumps(dict(screen=q['screen'],basis=q['basis'],rows=rows)))
