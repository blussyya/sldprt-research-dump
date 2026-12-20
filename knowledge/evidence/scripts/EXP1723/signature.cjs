function literalSignatures(g,bytes,n){
 const ix=new Map(g.nodes.map(x=>[x.index,x]));
 const spans=new Map();
 for(const s of g.spans)if(s.node!=null){if(!spans.has(s.node))spans.set(s.node,[]);spans.get(s.node).push(s);}
 const digest=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
 function payload(x){
   const fields=spans.get(x.index);
   assert(fields?.length && !g.header.littleEndian);
   return [x.name,x.length,fields.filter(s=>s.kind!=='p'&&!s.label.endsWith('.node_id')).map(s=>[s.label,s.kind,bytes.subarray(s.start,s.end).toString('hex')])];
 }
 const q=n.values,chart=ix.get(q.chart),lim=[ix.get(q.start),ix.get(q.end)],s=q.surface?.map(i=>ix.get(i));
 if(chart?.name!=='CHART'||lim.some(x=>x?.name!=='LIMIT')||lim.some(x=>x.values.type!=='L')||
    s?.length!==2||s.some(x=>!['PLANE','CONE','CYLINDER'].includes(x?.name)))return null;
 return {geometry:digest([payload(n),payload(chart),lim.map(payload),s.map(payload)]),
         curve:digest(payload(n)), chart:digest(payload(chart)),limits:digest(lim.map(payload)),supports:digest(s.map(payload))};
}
