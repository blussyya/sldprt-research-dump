from pathlib import Path
import sys

S,D=map(Path,sys.argv[1:])
a=(S/'EXP1776/inspect.inc').read_text()
b=a.split(' const all=g.nodes.filter',1)[0]
b=b.replace("const width={n:2,d:4,l:1}[kind];","const width={n:2,d:4,l:1,u:1}[kind];")
b=b.replace("return kind==='l'?Boolean(x):x;","return kind==='l'?Boolean(x):x;")
print(b+(D/'inspect.inc').read_text(),end='')
