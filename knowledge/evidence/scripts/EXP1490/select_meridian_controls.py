"""Select the accepted source rows for the reversed EDGE-sense control."""
import json
from pathlib import Path
import sys

key=lambda r:(r['h'],r['edge'])
wanted={key(r)for r in map(json.loads,Path(sys.argv[1]).open())
    if r['status']=='certified meridian graph'
    and max(r['startVertexDistanceMetresUpper'],r['endVertexDistanceMetresUpper'])<=1e-9}
for line in Path(sys.argv[2]).open():
    if key(json.loads(line))in wanted:
        sys.stdout.write(line)
