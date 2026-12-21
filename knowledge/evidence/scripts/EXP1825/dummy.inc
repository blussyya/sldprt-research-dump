   function chars(n){
     const m=located(n),s=m.spans.get(m.n.index)?.get('FIN.sense');
     assert(s.kind==='c'&&s.end-s.start===1&&String.fromCharCode(m.b[s.start])===n.values.sense);
     return [n.values.sense,s.start,m.section];
   }
   const dummyAudit=[...roster].sort((a,b)=>a-b).map(i=>{
     const own=N.get(i), mate=N.get(ptr(own,'other').i),e=N.get(ptr(own,'edge').i);
     assert(mate?.type===17&&e?.type===16&&ptr(mate,'other').i===i&&ptr(mate,'edge').i===e.index&&ptr(e,'owner').i===b.index);
     const signs=[chars(own),chars(mate)];
     assert(signs[0][0]!==signs[1][0]);
     const fields=Object.fromEntries(['loop','forward','backward','curve','next_at_vx'].map(k=>[k,ptr(mate,k)]));
     const face=fields.loop.state==='nonnull'?N.get(ptr(N.get(fields.loop.i),'face').i):null;
     const support=face?N.get(ptr(face,'surface').i):null;
     const curve=fields.curve.state==='nonnull'?N.get(fields.curve.i):null;
     const incidence=g.nodes.filter(n=>n.type===17&&n.values.edge===e.index).map(n=>n.index).sort((a,b)=>a-b);
     const vtarget=fields.next_at_vx.state==='nonnull'?N.get(fields.next_at_vx.i):null;
     const mateV=ptr(mate,'vertex');
     assert(!vtarget||vtarget.type===17);
     const nextAtVertexTarget=vtarget?{fin:vtarget.index,edge:ptr(vtarget,'edge').i,
       vertex:ptr(vtarget,'vertex').i,sameVertex:ptr(vtarget,'vertex').i===mateV.i}:null;
     return {edge:e.index,own:i,mate:mate.index,mateVertex:mateV.i,nextAtVertexTarget,signs,fields,incidence,primaryCurve:ptr(e,'curve'),
          peerFace:face?.index??null,peerSupport:support?[support.index,support.name]:null,peerCurve:curve?[curve.index,curve.name]:null,
          fiveLiteralNulls:Object.values(fields).every(q=>q.state==='null'&&q.i===0&&q.bytes===2)};
   });
