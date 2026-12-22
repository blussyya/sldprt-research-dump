from pathlib import Path
import sys
t,d=map(Path,sys.argv[1:])
p=t/'read.cjs'
s=p.read_text();mark='          fins.push(r);'
assert s.count(mark)==1
p.write_text(s.replace(mark,(d/'peer.inc').read_text()+mark))
