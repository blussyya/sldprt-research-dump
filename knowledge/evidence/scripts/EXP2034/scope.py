from collections import Counter
from pathlib import Path
import json
import lzma
import subprocess
import sys

s=Path(sys.argv[1]);m=sys.argv[2]
if m=='original':
    f=s/'EXP2033/original.json.xz'
    a=json.load(lzma.open(f))['rows']
    out=[r[:5]for r in a if r[4]-r[3]==44]
    assert len(out)==26 and len({r[0]for r in out})==1 and {r[2]for r in out}=={9000}
    print(json.dumps(dict(rows=out),separators=(',',':')))
elif m=='net':
    b=subprocess.check_output([sys.executable,'-B',s/'EXP2033/scope.py',s,'net'])
    sys.stdout.buffer.write(b)
else:
    raise SystemExit('unknown scope')
