   const other=N.get(n.values.fields[3]);
   const tail=g.spans.find(x=>x.node===other?.index&&x.label==='INT_VALUES.values');
   assert(other?.type===82&&tail?.kind==='d'&&tail.start>=other.start&&tail.end<=other.end);
   assert(tail.end-tail.start===4*other.length&&other.values.values.length===other.length);
   assert(other.values.values.every((x,j)=>get(tail.start+4*j)===x));
   const offsets=[span.start+4];
   if(w.length===12||w.length===13)offsets.push(span.start+28);
   const controls=offsets.map(a=>[-4,-2,2,4].map(dx=>[get(a+dx),get(a+4+dx)>>>0]));
   const model=N.get(f.values.surface);
   assert(model&&(g.header.littleEndian===false));
   nam.push([f.index,f.values.node_id??null,owner(f),n.index,span.start,w.values.values,
      tail.start,other.values.values,model.index,model.values.node_id??null,offsets,controls]);
