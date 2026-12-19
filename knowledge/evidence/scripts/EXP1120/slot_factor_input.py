"""Pass the fixed slot mass factor to the independent native integrator."""
import json
from pathlib import Path
import sys

values=json.loads(Path(sys.argv[1]).read_text())
out=[]
for r in values:
    out.append(dict(file=r['file'],config=r['config'],massAt=r['slotAt']+40,
                    parameter=[dict(stream=r['stream'],at=r['factorAt'],density=r['word'],shifted=r['matched'][1:])]))
print(json.dumps(out,indent=1))
