"""Read cylinder sense and add guarded complete-ring winding comparisons."""
from pathlib import Path
import sys
p,bands=map(Path,sys.argv[1:])
s=p.read_text()
t=s.index('  for(const n of g.nodes.filter(n=>n.name===\'TRIMMED_CURVE\')){')
e=s.index('  rows.sort',t)
s=s[:t]+bands.read_text()+s[e:]
s=s.replace('n.type===31)){','n.type===51)){').replace("assert(n.name==='CIRCLE'); bump('circles');","assert(n.name==='CYLINDER'); bump('cylinders');")
a='  const span=(n,k)=>S.get(n.index'
assert s.count(a)==1
s=s.replace(a,'  const span=(n,k)=>n&&S.get(n.index')
p0='    const a=span(n,k);\n    if(!a)return null;'
assert s.count(p0)==1
print(s,end='')
