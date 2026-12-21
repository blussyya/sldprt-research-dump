"""Emit the exact private window ledger from the published EXP2112 replay."""
from pathlib import Path
import sys

s=Path(sys.argv[1]).resolve()
p=s/'EXP2112/rank.py'
source=p.read_text()
cut='summary=dict(through=2093,byRole={'
assert source.count(cut)==1
code=source[:source.index(cut)]+"print(json.dumps(dict(rows=raw,grouped=out),separators=(',',':')))\n"
exec(compile(code,str(p),'exec'))
