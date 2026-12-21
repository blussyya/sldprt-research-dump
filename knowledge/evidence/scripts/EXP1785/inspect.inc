function senseOnly(b,g,r){
 const slots=g.spans.filter(x=>x.label==='B_CURVE.sense');
 const types=new Map(g.nodes.map(x=>[x.index,x]));
 const decl=g.edits.find(x=>x.type===134)?.fields.find(x=>x.name==='sense');
 if(slots.length)assert(decl.kind==='c'&&decl.count===1&&decl.transmit!==false);
 assert(slots.length===g.nodes.filter(n=>n.type===134).length);
 const m=new Map(g.spans.filter(x=>x.label==='node_index').map(x=>[x.value,x]));
 const rawPtr=a=>{const n=b.readInt16BE(a);return n>0?n-1:b.readInt16BE(a+2)*32767-n-1;};
 const refs=new Map(g.spans.filter(s=>/^(?:B_CURVE\.(?:nurbs|data)|NURBS_CURVE\.(?:bspline_vertices|knots|knot_mult))$/.test(s.label)).map(s=>[s.node+':'+s.label,s]));
 let isolated=0,compound=0;
 for(const s of slots){
  const n=types.get(s.node),p=m.get(s.node);
  assert(n?.type===134&&b.readInt16BE(n.start)===134&&rawPtr(p.start)===n.index);
  assert(s.kind==='c'&&s.end===s.start+1&&s.start>=n.start&&s.end<=n.end&&b[s.start]===43&&s.value==='+'&&n.values.sense==='+');
  const a=refs.get(n.index+':B_CURVE.nurbs'),d=refs.get(n.index+':B_CURVE.data');
  assert(types.get(a.value)?.type===136&&types.get(d.value)?.type===135);
  const fields=[a,d,...['bspline_vertices','knots','knot_mult'].map(k=>refs.get(a.value+':NURBS_CURVE.'+k))];
  for(const f of fields)assert(rawPtr(f.start)===f.value);
  for(const k of [-4,-2,2,4]){
   if(b[s.start+k]!==43)continue;
   isolated++;
   if(fields.every(f=>f.start+k>=0&&f.start+k+4<=b.length&&rawPtr(f.start+k)===f.value))compound++;
  }
 }
 return {spans:0,take:0,verifiedBytes:0,verifiedSpans:0,geometryOverlayBytes:0,
   sense:slots.map(s=>s.start).sort((a,b)=>a-b),isolated,compound};
}
