 function checkedSense(n){
   const s=span(n,'sense');assert(s?.kind==='c'&&s.end===s.start+1&&s.start>=n.start&&s.end<=n.end);
   const a=String.fromCharCode(xt[s.start]);assert((a==='+'||a==='-')&&a===s.value&&a===n.values.sense); return a;
 }
 function pairedPlane(t,sp,h,e,a,b,F,Q){
   assert(h.name==='PLANE'&&F&&Q&&ptr(sp,'surface')===h.index);
   function tolerance(n){
     const s=span(n,'tolerance');
     const d=g.edits.find(x=>x.type===n.type)?.fields.find(x=>x.name==='tolerance');
     assert(s&&d?.kind==='f'&&d.count===1&&d.transmit!==false);
     return toleranceRecord(xt,n,s,{});
   }
   const z=planarTrim(t,sp,h,F,Q);
   return {...z,edge:tolerance(e),vertices:[b,a].map(n=>tolerance(to(n,'vertex'))),
      senses:[t,sp,to(sp,'b_curve'),h,a,b].map(checkedSense)};
 }
