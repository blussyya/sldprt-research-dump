"""Pass the older slot records to the same signed arc comparison."""
from pathlib import Path
from subprocess import run
from tempfile import NamedTemporaryFile
import json,sys

here=Path(__file__).resolve().parent
with open(sys.argv[3]) as source:
    J=json.load(source)
rows=[]
for r in J['rows']:
    assert 'geometry' in r
    rows.append({**r,'match':True,'start':r['markerAt']})
with NamedTemporaryFile(mode='w',suffix='.json') as path:
    json.dump({'rows':rows},path)
    path.flush()
    run([sys.executable,'-B',str(here.parent/'EXP878'/'check_slot_arc_signs.py'),*sys.argv[1:3],path.name],check=True)
