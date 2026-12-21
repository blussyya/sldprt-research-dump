"""Add exact precision comparisons while retaining the prior incidence output."""
from pathlib import Path
import sys
prior,added=map(Path,sys.argv[1:])
s=prior.read_text()
keys=[
 ("return x?{result:'off',bin:powerBin(x,DD*power**2n)}",
  "return x?{result:'off',bin:powerBin(x,DD*power**2n),squaredRational:[x,DD*power**2n]}"),
 ("return w?{result:'off',bin:powerBin(w*w,AA*power**2n),sign:w>0n?1:-1}",
  "return w?{result:'off',bin:powerBin(w*w,AA*power**2n),sign:w>0n?1:-1,squaredRational:[w*w,AA*power**2n]}"),
 ("return v||q!==R*R?{result:'off'}:{result:'exact'};",
  "const V=sq(cross(W,A)); assert(V+v*v===q*power**2n);\n    return v||q!==R*R?{result:'off',radial:[V,R,v*v]}:{result:'exact'};"),
 ("return sq(cross(W,A))===R*R*power**2n?{result:'exact'}:{result:'off'};",
  "const Q=sq(cross(W,A));\n    assert(Q===sq(W)*power**2n-dot(W,A)**2n);\n    return Q===R*R*power**2n?{result:'exact'}:{result:'off',radial:[Q,R,0n]};"),
 ("  function addmiss(e,F,V,s,r,scope){",
  added.read_text()+"\n  function addmiss(e,F,V,s,r,scope){"),
 ("sign:r.sign??null});","sign:r.sign??null,limits:limits(e,F,V,s,r,scope)});"),
 ("return {stats,counts:cof,faceVerdicts,offUses:clashes,priorHits};",
  "return {stats,counts:cof,faceVerdicts,offUses:clashes,priorHits,bounds,bodyWord};"),
]
for a,b in keys:
    assert s.count(a)==1,a
    s=s.replace(a,b)
print(s,end='')
