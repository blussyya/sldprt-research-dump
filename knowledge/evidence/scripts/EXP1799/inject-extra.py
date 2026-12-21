"""Reproduce EXP1790 while reading the scoped original precision fields."""
from pathlib import Path
import sys
d=Path(sys.argv[1]);s=Path(sys.argv[2]).read_text()
a="function inputsToEvaluate("
b="return {surf:s.index,curve:nc.index,grid,uv:"
assert s.count(a)==s.count(b)==1
s=s.replace(a,(d/'precision.inc').read_text()+'\n'+a)
s=s.replace(b,"return {precision:precisionFields(t,sp,pf,pr),surf:s.index,curve:nc.index,grid,uv:")
sys.stdout.write(s)

