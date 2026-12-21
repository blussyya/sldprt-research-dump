function inspect(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])), ix=g.spans.filter(s=>s.label==='node_index');
 const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s])), order=new Map(g.nodes.map((n,i)=>[n.index,ix[i]]));
 function raw(a){const x=xt.readInt16BE(a);if(x>0)return [x-1,2];const y=xt.readInt16BE(a+2);assert(x<0&&y>0);return [32767*y-x-1,4];}
 function field(n,k){const s=spans.get(n.index+':'+n.name+'.'+k);assert(s&&s.start>=n.start&&s.end<=n.end);return s;}
 function anchor(n,d=0){
   if(n.start+d<0)return false;
   const s=order.get(n.index);
   if(xt.readInt16BE(n.start+d)!==n.type)return false;
   try{const [x,w]=raw(s.start+d);return x===n.index&&w===s.end-s.start;}catch{return false;}
 }
 function ptr(n,k){const s=field(n,k),[x,w]=raw(s.start);assert(anchor(n)&&s.kind==='p'&&w===s.end-s.start&&x===n.values[k]);return x;}
 const rows=[];
 for(const b of g.nodes.filter(n=>n.name==='BODY')){
   const s=field(b,'body_type');assert(anchor(b)&&s.kind==='u'&&s.end===s.start+1&&xt[s.start]===b.values.body_type);
   const regions=g.nodes.filter(n=>n.name==='REGION'&&n.values.body===b.index);
   const regionIDs=new Set(regions.map(n=>n.index));
   const shells=g.nodes.filter(n=>n.name==='SHELL'&&(n.values.body===b.index||regionIDs.has(n.values.region)));
   const shellIDs=new Set(shells.map(n=>n.index));
   const faces=g.nodes.filter(n=>n.name==='FACE'&&(shellIDs.has(n.values.shell)||shellIDs.has(n.values.front_shell)));
   const edges=g.nodes.filter(n=>n.name==='EDGE'&&n.values.owner===b.index);
   for(const n of regions)assert(ptr(n,'body')===b.index);
   for(const n of shells){const a=ptr(n,'body'),r=ptr(n,'region');assert(a===b.index||regionIDs.has(r));}
   for(const n of faces)assert(shellIDs.has(ptr(n,'shell'))||shellIDs.has(ptr(n,'front_shell')));
   for(const n of edges)assert(ptr(n,'owner')===b.index);
   const regionTypes=regions.map(n=>{const p=field(n,'type');assert(p.kind==='c'&&p.end===p.start+1&&String.fromCharCode(xt[p.start])===n.values.type);return n.values.type;}).sort();
   const dual=faces.filter(f=>f.values.shell!==f.values.front_shell&&shellIDs.has(f.values.shell)&&shellIDs.has(f.values.front_shell)).length;
   const topology=faces.length&&regionTypes.includes('S')?'face plus solid region':
     faces.length&&regionTypes.length&&regionTypes.every(x=>x==='V')?'faces with void regions only':
     faces.length?'faces with other region storage':edges.length?'edges without faces':'no owned faces or edges';
   const shifts=[-4,-2,2,4].filter(d=>s.start+d>=b.start&&s.start+d<b.end);
   rows.push({body:b.index,offset:s.start,code:xt[s.start],topology,regionTypes,shells:shells.length,faces:faces.length,dual,edges:edges.length,
     shifted:[shifts.length,shifts.filter(d=>xt[s.start+d]===xt[s.start]).length,shifts.filter(d=>xt[s.start+d]===xt[s.start]&&anchor(b,d)).length]});
 }
 return {rows,counts:{bodies:rows.length}};
}
