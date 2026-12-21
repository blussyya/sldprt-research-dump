"""Add finite planar geometry for every reciprocal Net plane pair."""
from pathlib import Path
import sys

base, plane = (Path(t).read_text() for t in sys.argv[1:])
anchor = " for(const e of g.nodes)if(e.type===16&&ptr(e,'curve')===0){"
item = "comparisons,open]);"
assert base.count(anchor)==base.count(item)==1
extra = """
 function precision(n,k){
   const s=span(n,k);
   if(!s){assert(!Object.hasOwn(n.values,k));return null;}
   assert(s.kind==='f'&&s.end-s.start===8&&s.start>=n.start&&s.end<=n.end);
   const hex=xt.subarray(s.start,s.end).toString('hex');
   assert(Object.is(s.value,hex==='c2bc928f996e0000'?null:xt.readDoubleBE(s.start)));
   return [s.start,hex];
 }
"""
append = """comparisons,open,(()=> {
       const opposite=to(ownFace(q,b),'surface');
       if(host.name!=='PLANE'||opposite?.name!=='PLANE'||!F||!Q)return null;
       const a0=to(q,'vertex'),a1=to(f,'vertex');
       const order=[a0.index,a1.index];
       const senses=[q,f].map(u=>{
         const s=span(u,'sense');assert(s?.kind==='c'&&s.end-s.start===1);
         const c=String.fromCharCode(xt[s.start]);assert(c===s.value&&c===u.values.sense&&['+','-'].includes(c));return c;
       });
       const d=to(to(sp,'b_curve'),'nurbs');
       return {
         shape:d?.type===136?planarTrim(t,sp,host,F,Q):null,
         order,senses,edgePrecision:precision(e,'tolerance'),
         vertexPrecision:[a0,a1].map(u=>precision(u,'tolerance')),
       };
     })()]);"""
sys.stdout.write(base.replace(anchor, plane+extra+anchor).replace(item,append))
