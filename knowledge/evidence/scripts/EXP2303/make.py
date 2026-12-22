from pathlib import Path
import sys
s,d=map(Path,sys.argv[1:])
a=(s/'EXP1744/read-net.cjs').read_text();b=(s/'EXP2273/native.inc').read_text()
b=b[:b.index(' for(const id of')]
assert b.count(' /* RAW EVALUATOR INPUT */')==1
b=b.replace(' /* RAW EVALUATOR INPUT */',' '+(s/'EXP1790/extract.inc').read_text())
print(a[:a.index('function extract')]+b+(d/'finish.inc').read_text(),end='')
