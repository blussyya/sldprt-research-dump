"""Reuse the earlier exact native LINE and PLANE raw-loop guards."""
from pathlib import Path
import sys
base,tail=(Path(p).read_text() for p in sys.argv[1:])
print(base.split('const out=[];\nfor(const [group,root]')[0])
print(tail)
