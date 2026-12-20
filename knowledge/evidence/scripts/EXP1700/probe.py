"""Inspect ordered native curve memberships on the exact proven EDGE chains."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a="const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};"
assert a in s
s=s.replace(a,Path(sys.argv[2]).read_text()+a)
s=s.replace("assignmentDigest,notes,excluded,refused};","assignmentDigest,notes,excluded,refused,onCurve,onReject,resultOnCurve,controlOnCurve};")
sys.stdout.write(s)
