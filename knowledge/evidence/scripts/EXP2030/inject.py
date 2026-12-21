from pathlib import Path
import sys

S, D = map(Path,sys.argv[1:])
p = (S/'EXP1730/read.cjs').read_text()
a = p.index('function inspect(xt,g,t,proof){')
b = p.index('let oleLib;',a)
old=(S/'EXP1853/chain.inc').read_text().split('const snap=new Map();',1)[0]
p = p[:a]+old+'const snap=new Map();\nlet ordinaryHistory;\n'+(D/'history.inc').read_text()+p[b:]
key = '    const data=inspect(xt,g,t,proof);'
assert p.count(key)==1
print(p.replace(key,'    ordinaryHistory=pp=>rosterFromHistory(archive??(oleLib??=library(R,S)).archive(raw),pp);\n'+key),end='')
