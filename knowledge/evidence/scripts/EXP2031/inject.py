"""Add the body roster comparison to the published ordinary-only archive reader."""
from pathlib import Path
import sys

s,d=map(Path,sys.argv[1:])
p=(s/'EXP1730/read.cjs').read_text()
a=p.index('function inspect(xt,g,t,proof){')
b=p.index('let oleLib;',a)
old=(s/'EXP1967/inspect.inc').read_text().replace('function inspect(', 'function inspectLocal(',1)
p=p[:a]+old+'\n'+(d/'body.inc').read_text()+p[b:]
key='    const data=inspect(xt,g,t,proof);'
assert p.count(key)==1
print(p.replace(key,'    ordinary=pp=>rosterFromHistory(archive??(oleLib??=library(R,S)).archive(raw),pp);\n'+key),end='')
