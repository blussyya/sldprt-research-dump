function bits(x){
 const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');
}
const raw=[],refused=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const f=fs.readFileSync(path.join(root,name)),h=hash(f),q=proof.get(h);if(!q||q.group!==group)continue;
 proof.delete(h);
 const M=graph(f,q),N=new Map(M.sourceParsed.nodes.map(n=>[n.index,n])),active=new Set();
 for(const face of M.faces)if(face.surface.type==='bspline')active.add('B_SURFACE:'+face.surface.node);
 for(const edge of M.edges.values()){
  let c=edge.curve;while(c?.type==='trimmed')c=c.basis;
  if(c?.type==='bspline')active.add('B_CURVE:'+c.node);
  if(c?.type==='spcurve')active.add('SP_CURVE:'+c.node);
 }
 const rawCounts=new Map();
 for(const n of N.values()){
  const key=n.name+':'+n.values.node_id;
  if(active.has(key))rawCounts.set(key,(rawCounts.get(key)||0)+1);
 }
 for(const node of N.values()){
  const key=node.name+':'+node.values.node_id;
  if(!active.has(key)||rawCounts.get(key)!==1)continue;
  let B=node;
  if(node.name==='SP_CURVE')B=N.get(node.values.b_curve);
  const p=N.get(B.values.nurbs)?.values;if(!p?.rational)continue;
  const arr=N.get(p.bspline_vertices).values.vertices,dim=p.vertex_dim;
  const words=[],counts={xyz:0,unchanged:0,changed:0,zeroWeight:0,nonfinite:0};
  let maxWordDifference=0,maxEuclideanControl=0, minPositiveWeight=Infinity;
  for(let i=0;i<arr.length;i+=dim){
    const w=arr[i+dim-1],rounded=[];
    if(w===0)counts.zeroWeight++;
    if(w>0)minPositiveWeight=Math.min(minPositiveWeight,w);
    for(let j=0;j<dim-1;j++){
      const x=arr[i+j],e=x/w,y=e*w;
      counts.xyz++;
      if(!Number.isFinite(x)||!Number.isFinite(y))counts.nonfinite++;
      if(Object.is(x,y))counts.unchanged++;else counts.changed++;
      if(Number.isFinite(y)){
          maxWordDifference=Math.max(maxWordDifference,Math.abs(x-y));
          maxEuclideanControl=Math.max(maxEuclideanControl,Math.abs(e));
      }
      rounded.push(bits(e));
    }
    words.push({w:bits(w),stored:arr.slice(i,i+dim-1).map(bits),rounded});
  }
  const knot=(m,k)=>{
   const mult=N.get(m).values.mult,values=N.get(k).values.knots;
   if(mult.length!==values.length||!mult.every(x=>Number.isSafeInteger(x)&&x>0))return null;
   if(!values.every((x,i)=>Number.isFinite(x)&&(!i||x>values[i-1])))return null;
   return {m:mult,k:values.map(bits)};
  };
  const curves=node.name!=='B_SURFACE';
  const K=curves?[knot(p.knot_mult,p.knots)]:[knot(p.u_knot_mult,p.u_knots),knot(p.v_knot_mult,p.v_knots)];
  const degrees=curves?[p.degree]:[p.u_degree,p.v_degree];
  const grid=curves?[p.n_vertices]:[p.n_u_vertices,p.n_v_vertices];
  if(K.some(x=>!x)||words.length!==grid.reduce((a,b)=>a*b,1)||
     !grid.every((n,i)=>K[i].m.reduce((x,y)=>x+y,0)===n+degrees[i]+1)){
    refused.push({h,code:q.code,group,node:node.values.node_id,archiveIndex:node.index,
      kind:node.name,reason:'knot occupancy guard'});
    continue;
  }
  raw.push({h,code:q.code,group,node:node.values.node_id,archiveIndex:node.index,
      kind:node.name,grid,degrees,dim,counts,stats:{maxWordDifference,maxEuclideanControl,
      minPositiveWeight:Number.isFinite(minPositiveWeight)?minPositiveWeight:null},words,K});
 }
}
assert.equal(proof.size,0);
for(const r of raw.concat(refused).sort((a,b)=>a.h.localeCompare(b.h)||a.archiveIndex-b.archiveIndex))console.log(JSON.stringify(r));
