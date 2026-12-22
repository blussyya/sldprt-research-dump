import json
from pathlib import Path
import subprocess
import sys

s,t=map(Path,sys.argv[1:])
p=s/'EXP2213'
subprocess.run([sys.executable,'-B',str(p/'prepare.py'),str(s),str(t),str(p)],check=True)
roster=t/'roster.json'
target={'7cfc0b37':299,'fa725a5a':283}
rows=[r|dict(wanted=[target[r['h'][:8]]]) for r in json.loads(roster.read_bytes()) if r['h'][:8] in target]
assert len(rows)==2 and all(r['wanted'][0]==target[r['h'][:8]] for r in rows)
roster.write_text(json.dumps(rows,sort_keys=True))
reader=t/'read.cjs'
src=reader.read_text()
mark='faceSense:physicalSense(f),loops:[],'
assert src.count(mark)==1
reader.write_text(src.replace(mark,'faceSense:physicalSense(f),surfaceSense:physicalSense(surface),loops:[],'))
