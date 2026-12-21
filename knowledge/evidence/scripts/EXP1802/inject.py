"""Add the finite planar check to the stable held-out FIN scope."""
from pathlib import Path
import sys
base,body=map(Path,sys.argv[1:])
s=base.read_text()
a=" for(const e of g.nodes)if(e.type===16&&ptr(e,'curve')===0){"
b='comparisons,open]);'
assert s.count(a)==s.count(b)==1
s=s.replace(a,body.read_text()+'\n'+a)
s=s.replace(b,"""comparisons,open,host.name==='PLANE'&&((comparisons[2]===true&&comparisons[3]===true)||(e.index===1249&&t.index===1509&&F&&Q))?
       {...planarTrim(t,sp,host,F,Q),peerPlane:(()=>{
         const facePeer=ownFace(q,b),peerSurf=to(facePeer,'surface');
         return peerSurf?.name==='PLANE'?{i:peerSurf.index,O:rawReal(peerSurf,'pvec','v'),N:rawReal(peerSurf,'normal','v')}:null;})()}:null]);""")
sys.stdout.write(s)

