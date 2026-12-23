import json,hashlib,subprocess,sys
from pathlib import Path
S=Path(sys.argv[1]).resolve()
b=subprocess.check_output(['python3','-B',str(S/'EXP2181/rank.py'),str(S)],timeout=180)
assert hashlib.sha256(b).hexdigest()=='e77a08ed2ff308dfe6cd2c6d3a651e68085f6e3a05ebd3d65e4712a3182ce2ba'
rows=[r for r in json.loads(b)['rows'] if r[5:7]==['parameter.headerTailUnknown','parameter.nameNode'] and r[8]=='Config-N-ResolvedFeatures']
assert len(rows)==280 and sum(r[4]-r[3] for r in rows)==29841
print(json.dumps(dict(rows=rows),sort_keys=True,separators=(',',':')))
