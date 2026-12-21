function inspect(b,g){
 const prior=priorInspect(b,g), nodes=new Map(g.nodes.map(n=>[n.index,n])), spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const defs=g.edits.find(n=>n.type===41)?.fields, inds=g.spans.filter(s=>s.label==='node_index'), indices=new Map(g.nodes.map((n,i)=>[n.index,inds[i]]));
 const C={}, out=[],map=new Map();
 const add=(k,n=1)=>{C[k]=(C[k]??0)+n;};
 const field=(n,k)=>spans.get(n.index+':'+n.name+'.'+k);
 const ptr=(a)=>{if(a<0||a+2>b.length)return null;const q=b.readInt16BE(a);if(q>0)return q-1;if(q>=0||a+4>b.length)return null;const h=b.readInt16BE(a+2);return h>0?h*32767-q-1:null;};
 for(const n of g.nodes.filter(n=>n.type===41)){
  const chars=defs.filter(d=>d.kind==='c'&&d.count===1&&d.transmit!==false);
  const names=chars.map(d=>d.name);assert(names.length===2&&names.includes('type'));
  const extra=names.find(k=>k!=='type'), ts=field(n,'type'), es=field(n,extra), hs=field(n,'hvec'),ix=indices.get(n.index);
  assert(b.readUInt16BE(n.start)===41&&ptr(ix.start)===n.index&&ix.value===n.index);
  for(const s of [ts,es])assert(s.kind==='c'&&s.start>=ix.end&&s.end===s.start+1&&s.end<=n.end&&String.fromCharCode(b[s.start])===s.value);
  assert(hs.kind==='h'&&hs.end-hs.start===24*n.length&&hs.end<=n.end);
  const t=ts.value, e=b[es.start];add('slotName.'+extra);add('record.'+t+'.'+e+'.'+n.length);
  for(const shift of [-4,-2,2,4]){
   add('shiftTrials');
   if(b[es.start+shift]===e)add('isolatedShiftMatches');
   if(b[es.start+shift]===e&&b[ts.start+shift]===b[ts.start]&&ptr(ix.start+shift)===n.index&&n.start+shift>=0&&b.readUInt16BE(n.start+shift)===41)add('compoundShiftMatches');
  }
  map.set(n.index,[t,e,hs]);
  out.push([n.index,ts.start,es.start,t,e,n.length]);
 }
 for(const c of prior?.rows??[]){
  const chart=c.chartRange[0];
  if(c.limit[0]===c.limit[1])add('sharedNode.'+nodes.get(c.limit[0]).values.type);
  c.limit.forEach((id,slot)=>{
   const [t,e,h]=map.get(id);
   for(let a=h.start;a<h.end;a+=24){
    const hits=[];
    for(let i=0;i<c.count;i++)if(b.subarray(a,a+24).equals(b.subarray(chart+24*i,chart+24*(i+1))))hits.push(i);
    const role=hits.length===0?'noChart':hits.length>1?'repeated':hits[0]===(slot?c.count-1:0)?'orderedOuter':
      hits[0]===(slot?0:c.count-1)?'oppositeOuter':'interior';
    add(['qualified',slot?'end':'start',t,e,(a-h.start)/24,role].join('.'));
   }
  });
 }
 return out.length||prior?{counts:C,limits:out,qualified:prior?.rows.length??0}:null;
}
