from pathlib import Path
import sys
s,d=map(Path,sys.argv[1:]);b=s/'EXP2205/check.py';t=b.read_text();a=t.rfind('print(json.dumps(');assert a>0
print(t[:a]+(s/'EXP2195/projection.inc').read_text()+(d/'whole.inc').read_text(),end='')
