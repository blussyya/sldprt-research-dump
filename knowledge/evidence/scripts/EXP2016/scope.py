from pathlib import Path
import json,sys
parent=Path(sys.argv[1])
rows=json.loads(parent.read_text())['rows']
want=[r for r in rows if r[4]-r[3]==122 and r[5:7]==['cmgrClockGraph.secondEmptyCString','cmgrPrecompact.savedReleaseLowLE16']]
assert len(want)==100
print(json.dumps({'rows':want},separators=(',',':')))
