from pathlib import Path
import sys

s, d = map(Path, sys.argv[1:])
base = (s / 'EXP1894/read.cjs').read_text()
anchor = ' return {source:w.source,encoding:w.enc,bodyCount:b.length'
assert base.count(anchor) == 1
base = base.replace(anchor, (d / 'names.inc').read_text() + anchor)
base = base.replace('bodyHeads,rootNodes,finOnly};', 'bodyHeads,rootNodes,finOnly,names};')
print(base, end='')
