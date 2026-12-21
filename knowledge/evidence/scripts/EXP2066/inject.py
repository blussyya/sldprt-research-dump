from pathlib import Path
import subprocess,sys
s=Path(sys.argv[1]); d=Path(__file__).parent
b=subprocess.check_output([sys.executable,'-B',str(s/'EXP1875/make.py'),str(s),str(s/'EXP1843')],text=True)
j=b.index("const order=['46c25b07','069983f5'];") if "const order=['46c25b07','069983f5'];" in b else b.index('const reports=[];')
print(b[:j]);print((d/'whole.inc').read_text());print((d/'selected.inc').read_text())
