from pathlib import Path
import subprocess,sys
s,e,b=map(Path,sys.argv[1:]);d=Path(__file__).parent
base=subprocess.check_output([sys.executable,'-B',str(e/'make.py'),str(s),str(b)],text=True)
j=base.index("const order=['46c25b07','069983f5'];")
print(base[:j]);print((d/'distance.inc').read_text());print((d/'select.inc').read_text())
