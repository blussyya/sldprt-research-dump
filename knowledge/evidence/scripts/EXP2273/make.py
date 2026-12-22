import sys
from pathlib import Path
S=Path(sys.argv[1]); d=Path(sys.argv[2])
s=(S/'EXP1744/read-net.cjs').read_text()
lead=s[:s.index('function extract')]
a=(d/'native.inc').read_text()
a=a.replace('/* RAW EVALUATOR INPUT */',(S/'EXP1790/extract.inc').read_text())
print(lead+a,end='')
