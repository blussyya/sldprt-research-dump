"""Add literal geometry without changing the reproduced topology report."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='for(const f of fs.readdirSync(D,{recursive:true}).sort()){'
b='return {index,source,digest,at:s.start,g,bodies:L.bodies(g)};'
c='   groups.push({top,stream:r[1]'
assert s.count(a)==s.count(b)==s.count(c)==1
s=s.replace(a,Path(sys.argv[2]).read_text()+'\n'+a)
s=s.replace(b,'return {index,source,digest,at:s.start,g,bodies:L.bodies(g),bytes};')
s=s.replace(c,'   if(h.startsWith(\'c292e7e2\'))console.error(JSON.stringify({h,digest:f.digest,body:b.ptr,atom:b.atom,...geometry(f,N,edges,ownedFaces,B,f.bytes)}));\n'+c)
print(s,end='')
