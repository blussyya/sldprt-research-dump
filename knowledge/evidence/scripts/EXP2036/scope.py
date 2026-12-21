from pathlib import Path
import json,lzma,subprocess,sys

s,m=Path(sys.argv[1]),sys.argv[2]
if m=='original':
    g=[t[:5]for t in json.load(lzma.open(s/'EXP2033/original.json.xz'))['rows'] if t[4]-t[3]in (224,232)]
    assert len(g)==21
    print(json.dumps(dict(rows=g),separators=(',',':')))
elif m=='net':
    sys.stdout.buffer.write(subprocess.check_output([sys.executable,'-B',s/'EXP2033/scope.py',s,'net']))
else:raise SystemExit('unknown scope')
