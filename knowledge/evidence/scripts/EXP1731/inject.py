"""Read surface-support rings in the pinned LocalBodies replay."""
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_text()
anchor = 'const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};'
result = 'assignmentDigest,notes,excluded,refused};'
assert source.count(anchor) == source.count(result) == 1
sys.stdout.write(source.replace(anchor,Path(sys.argv[2]).read_text()+anchor).replace(
    result,'assignmentDigest,notes,excluded,refused,vertexRoles,vertexReject,vertexCounts,vertexControls};'))
