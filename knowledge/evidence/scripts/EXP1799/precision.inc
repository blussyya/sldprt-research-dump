function precisionFields(t,sp,pf,pr){
 if(![659,673,685,696].includes(t.index)||!h.startsWith('3c4752f1'))return null;
 const fin=N.get(ptr(t,'owner').i), edge=N.get(ptr(fin,'edge').i), body=N.get(ptr(edge,'owner').i);
 const loop=N.get(ptr(fin,'loop').i), face=N.get(ptr(loop,'face').i);
 assert(face.index===646&&body.index===2&&pr?.p&&pf?.p);
 const va=N.get(ptr(pr.p,'owner').i),vz=N.get(ptr(pf.p,'owner').i);
 function quantity(n,k){
   const p=located(n),ss=p.spans.get(p.n.index)?.get(n.name+'.'+k);
   if(!ss){
     assert(!Object.hasOwn(n.values,k)&&!Object.hasOwn(p.n.values,k));
     return [n.name,n.index,k,'omitted',null,null];
   }
   assert(ss.kind==='f'&&ss.end-ss.start===8&&!p.le&&ss.start>=p.n.start&&ss.end<=p.n.end);
   const v=p.b.subarray(ss.start,ss.end),literal=v.toString('hex');
   assert(Object.is(literal==='c2bc928f996e0000'?null:v.readDoubleBE(),ss.value));
   return [n.name,n.index,k,literal==='c2bc928f996e0000'?'nullSentinel':'f64',ss.start,literal];
 }
 return {common:[[body,'res_linear'],[face,'tolerance'],[edge,'tolerance'],[sp,'tolerance_to_original']].map(a=>quantity(...a)),
         vertex:[va,vz].map(v=>quantity(v,'tolerance'))};
}

