from pathlib import Path
import sys

s, d = map(Path, sys.argv[1:])
v = (s/'EXP1894/read.cjs').read_text()
mark = ' return {source:w.source,encoding:w.enc,bodyCount:b.length'
assert v.count(mark)==1
print(v.replace(mark,(d/'names.inc').read_text()+mark).replace('bodyHeads,rootNodes,finOnly};','bodyHeads,rootNodes,finOnly,audited};'),end='')
