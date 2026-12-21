"""Add raw p-curve and support arrays to the existing active FIN source replay."""
from pathlib import Path
import sys
src, add = map(Path, sys.argv[1:])
s=src.read_text()
a='function curveWitness('
b='return {aux:si,owner:ptr(t,'
a2=' const pf=pointFrom(l,b),pr=pointFrom(r,b);'
assert s.count(a2)==1
s=s.replace(a2,a2+'''
 const rl=ptr(r,'loop').i,rf=rl?N.get(ptr(N.get(rl),'face').i):null;
 const opposite=rf?N.get(ptr(rf,'surface').i):null;
 let opposingRaw=null;
 if(h.startsWith('3c4752f1')&&((es.index===602&&l.index===597)||(es.index===705&&l.index===671))){
   assert(ptr(l,'other').i===r.index&&ptr(r,'other').i===l.index&&ptr(r,'edge').i===es.index);
   opposingRaw={fin:r.index,face:rf?.index??null,curve:ptr(r,'curve').i,kind:opposite?.name??null,surface:opposite?.index??null};
   if(opposite?.name==='PLANE'){
      opposingRaw.O=rawFloat(opposite,'pvec','v');opposingRaw.A=rawFloat(opposite,'normal','v');
   }
   if(opposite?.name==='TORUS'){
      opposingRaw.O=rawFloat(opposite,'centre','v');opposingRaw.A=rawFloat(opposite,'axis','v');
      opposingRaw.R=rawFloat(opposite,'major_radius','f');opposingRaw.r=rawFloat(opposite,'minor_radius','f');
   }
   if(opposite?.name==='CYLINDER'){
      opposingRaw.O=rawFloat(opposite,'pvec','v');opposingRaw.A=rawFloat(opposite,'axis','v');opposingRaw.R=rawFloat(opposite,'radius','f');
   }
 }
''')
assert s.count(a)==s.count(b)==1
sys.stdout.write(s.replace(a,add.read_text()+'\n'+a).replace(
    b,'return {opposingRaw,geometrySource:inputsToEvaluate(t,basis,pf,pr),aux:si,owner:ptr(t,'))

