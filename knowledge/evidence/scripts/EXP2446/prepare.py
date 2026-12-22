from pathlib import Path
import sys

s,t,d=map(Path,sys.argv[1:])
src=(s/'EXP1894/read.cjs').read_text()
src=src.replace('r.code<=3400',"r.code===629||r.h.startsWith('fd0dac44')")
src=src.replace('wanted.length,14','wanted.length,2')
mark=' const rootNodes=g.nodes.filter(n=>n.type===101)'
assert src.count(mark)==1
src=src.replace(mark,(d/'legacy-geometry.inc').read_text()+'\n'+mark)
mark='unresolved:miss,counts,bodyHeads,rootNodes,finOnly};'
assert src.count(mark)==1
(t/'source.cjs').write_text(src.replace(mark,'unresolved:miss,counts,bodyHeads,rootNodes,finOnly,localGeometry};'))
