"""EXP-556. Compare scratch STEP outputs to the unmodified references."""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE/'EXP447'))
from compare_steps import check

references, outputs = map(Path,sys.argv[1:])
reports = {}
for p in sorted(outputs.glob('*.step')):
    sample = p.stem.split('-')[0]
    reports[p.stem] = check(references/(sample+'.step'),p)
print(json.dumps(reports,sort_keys=True,indent=2))
