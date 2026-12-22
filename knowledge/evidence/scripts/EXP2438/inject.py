from pathlib import Path
import sys
s, d = map(Path, sys.argv[1:])
p = s / 'EXP2044/independent/read.cjs'
a = '   nam.push([f.index,f.values.node_id??null,owner(f),n.index,span.start,w.values.values]);'
v = p.read_text()
assert v.count(a) == 1
print(v.replace(a, (d / 'extra.inc').read_text().rstrip()), end='')
