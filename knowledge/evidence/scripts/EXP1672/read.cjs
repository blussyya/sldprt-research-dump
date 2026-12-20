const inventory=[];
for(const [group,home] of [['original',ORI],['net',NET]])for(const fn of fs.readdirSync(home,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(fn)||fn.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(home,fn)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;
 proof.delete(h);
 if(!["0376487174fb6de90bc45d284800ecb425a989f5621f84fcff42ad8c406f87f9", "3c4752f1edd6c3ab1f0ae159723c3287a19c241076b9c48b722b0ff1d870954c"].includes(h))continue; const g=graph(raw,q),P=g.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),hidden=new Set(P.hidden??[]);
 const owned=(f,b)=>[f.values.shell,f.values.front_shell].some(k=>N.get(k)?.values.body===b);
 const shape=(f)=>{
  const s=N.get(f.values.surface),loops=[],seen=new Set();
  for(let j=f.values.loop;j;){
   const l=N.get(j);if(l?.name!=='LOOP'||l.values.face!==f.index||seen.has(j))break;
   seen.add(j);const E=new Set(),edges=[];let k=l.values.fin;
   while(k&&!E.has(k)){
    const fin=N.get(k),a=N.get(fin?.values.edge),o=N.get(fin?.values.other),c=N.get(a?.values.curve);
    if(fin?.name!=='FIN'||fin.values.loop!==j)break;
    E.add(k);edges.push([a?.index??null,c?.name??null,N.get(c?.values.basis_curve)?.name??null,
                     N.get(fin.values.curve)?.name??null,N.get(o?.values.curve)?.name??null,
                     fin.values.vertex??null,o?.values.vertex??null]);
    k=fin.values.forward;
   }
   loops.push([j,k===l.values.fin&&E.size>0,edges]);
   j=l.values.next;
  }
  return {face:f.index,faceId:f.values.node_id,support:s?.index??null,kind:s?.name??null,loops};
 };
 for(const n of P.nodes){
  if(n.name!=='BODY'||![2,3].includes(n.values.body_type)||hidden.has(n.index))continue;
  const own=P.nodes.filter(x=>x.name==='FACE'&&owned(x,n.index));
  const rawEdges=P.nodes.filter(x=>x.name==='EDGE'&&x.values.owner===n.index);
  if(own.length<2)continue;
  inventory.push({h,group,config:q.sel.selected,code:q.code,body:n.index,kind:n.values.body_type===2?'wire':'sheet',
                 typedMember:L.bodies({nodes:P.nodes}).find(x=>x.ptr===n.index)?.member??null,
                 nativeFaceCount:own.length,faces:own.map(shape),
                 edgeCount:rawEdges.length,wireEdges:n.values.body_type===2?rawEdges.map(e=>{
   const a=N.get(e.values.fin),b=N.get(a?.values.other),c=N.get(e.values.curve);
   return [e.index,c?.name??null,N.get(c?.values.basis_curve)?.name??null,a?.values.vertex??null,b?.values.vertex??null];
  }):[]});
 }
}
assert.equal(proof.size,0);
console.log(JSON.stringify(inventory.sort((a,b)=>a.h.localeCompare(b.h)||a.body-b.body)));
