from pathlib import Path
import sys
S,D=map(Path,sys.argv[1:])
s=(S/'EXP1894/read.cjs').read_text()
s=s.replace('r.code<=3400',"r.h.startsWith('77b81e1c')").replace('wanted.length,14','wanted.length,1')
q="const safe=ent.entries.filter(e=>e.type===2&&/^(?:Config-[0-9]+-Body|Default|Config-0|Definition)$/i.test(e.name));"
assert s.count(q)==1
s=s.replace(q,"const safe=ent.entries.filter(e=>e.type===2&&e.name===source);")
assert s.count("[['original',ORIG],['net',NET]]")==1
s=s.replace("[['original',ORIG],['net',NET]]","[['original',ORIG]]")
a=' const rootNodes=g.nodes.filter(n=>n.type===101)'
assert s.count(a)==1
s=s.replace(a,(D/'ring.inc').read_text()+'\n'+a)
a='unresolved:miss,counts,bodyHeads,rootNodes,finOnly};'
assert s.count(a)==1
print(s.replace(a,'unresolved:miss,counts,bodyHeads,rootNodes,finOnly,sharing};'),end='')
