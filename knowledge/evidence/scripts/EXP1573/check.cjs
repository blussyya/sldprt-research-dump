// Prove a selected LINE-and-PLANE shell equals the boundary of its exact convex hull.
function hull(v){
 const a=v[0], B=v.slice(1).map(p=>subtract(p,a)), b=B.find(x=>x.some(Boolean));
 if(!b)return false;
 const c=B.map(x=>cross(b,x)).find(x=>x.some(Boolean));
 return Boolean(c&&B.some(d=>dot(c,d)!==0n));
}
function enumerateFacets(points){
 const V=[...points].sort((a,b)=>a[0]-b[0]), n=V.length;
 if(n>32)return null;
 const facets=new Set();
 let triples=0,zero=0;
 for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)for(let k=j+1;k<n;k++){
   triples++;
   const a=V[i][1],b=V[j][1],c=V[k][1],normal=cross(subtract(b,a),subtract(c,a));
   if(!normal.some(Boolean)){zero++;continue;}
   const F=[];
   let pos=0,neg=0;
   for(const [id,x]of V){
     const r=sign(dot(normal,subtract(x,a)));
     if(r<0)neg++;
     else if(r>0)pos++;
     else F.push(id);
   }
   if(pos&&neg)continue;
   assert(pos||neg);
   facets.add(F.join(','));
 }
 return {facets:[...facets].sort(),triples,zero};
}
function certify(M,N,F,E,V,p){
 const B=M.bodies;
 const bad=(status,face)=>({status,face});
 if(B.length!==1||B[0].type!=='solid')return bad('not one selected solid');
 const hidden=new Set(p.hidden??[]);
 const rawBodies=p.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index));
 if(rawBodies.length!==1||rawBodies[0].values.body_type!==1||rawBodies[0].values.highest_node_id!==B[0].id)
   return bad('raw BODY bind mismatch');
 const rawBody=rawBodies[0].index;
 const regs=B[0].regions, rs=regs.filter(r=>r.type==='solid'), rv=regs.filter(r=>r.type==='void');
 if(regs.length!==rs.length+rv.length||rs.length!==1||rs[0].shells.length!==1||rv.length>1)
   return bad('not one solid region shell');
 const sh=rs[0].shells[0];
 if(rv.length!==1||rv[0].shells.length!==1||rv[0].shells[0].faces.length||
    !eq([...rv[0].shells[0].reversed].sort((a,b)=>a-b),[...sh.faces].sort((a,b)=>a-b)))
   return bad('void region lacks the reversed solid shell');
 if(sh.reversed.length||sh.faces.length<4||sh.faces.length!==M.faces.length||new Set(sh.faces).size!==M.faces.length)
   return bad('shell count or orientation disagreement');
 if(!M.faces.every(f=>f.body===rawBody&&sh.faces.includes(f.id)&&f.surface.type==='plane'&&f.loops.length===1))
   return bad('not all single-loop plane faces');
 if(![...M.edges.values()].every(e=>e.curve.type==='line'&&!e.tolerant&&e.v?.length===2&&E.get(e.id)?.values.owner===rawBody))
   return bad('not direct two-end LINE edges');
 if([...M.edges.values()].some(e=>e.pcurves.length))return bad('separate FIN carrier needs exact join');
 const vIds=new Set([...M.edges.values()].flatMap(e=>e.v));
 if(vIds.size!==M.vertices.size||vIds.size<4)return bad('unused or too few native vertices');
 const points=new Map(),seenPoints=new Set();
 for(const id of vIds){
   const X=V.get(id),P=N.get(X?.values.point);
   if(X?.name!=='VERTEX'||X.values.owner!==rawBody||P?.name!=='POINT'||!eq(M.vertices.get(id).p,P.values.pvec))
     return bad('raw point mismatch');
   const q=vec(P.values.pvec),k=q.join(',');
   if(seenPoints.has(k))return bad('duplicated geometric vertex');
   seenPoints.add(k);points.set(id,q);
 }
 if(!hull([...points.values()]))return bad('not full dimensional');
 const uses=new Map(),faces=[],facetKeys=[];
 let locations=0,nonzero=0;
 for(const f of M.faces){
   const local=check(f,M,N,F,E,V);
   if(local.contain?.status!=='strict geometric containment'||local.loops.length!==1||
      local.loops[0].shape!=='line polygon'||local.loops[0].winding!==1)
     return bad('face exact loop refused',f.id);
   const loop=f.loops[0];
   const boundary=new Set();
   for(const c of loop.coedges){
     const e=M.edges.get(c.edge);
     boundary.add(e.v[0]);boundary.add(e.v[1]);
     let z=uses.get(e.id);
     if(!z)uses.set(e.id,z=[]);
     z.push([f.id,c.sense]);
   }
   if(boundary.size!==loop.coedges.length)return bad('face vertex count mismatch',f.id);
   const raw=F.get(f.id),S=N.get(raw.values.surface),O=vec(S.values.pvec);
   const axis=vec(S.values.normal).map(q=>q*BigInt(local.direction));
   let strict=0;
   for(const [id,v]of points){
     locations++;
     const s=dot(axis,subtract(v,O));
     if(boundary.has(id)?s!==0n:s>=0n)return bad('not a complete supporting facet',f.id);
     strict+=s<0n;
   }
   if(!strict)return bad('empty inward halfspace witness',f.id);
   nonzero+=strict;
   facetKeys.push([...boundary].sort((a,b)=>a-b).join(','));
   faces.push({face:f.id,surface:f.surface.node,count:boundary.size,finDigest:local.loops[0].chainDigest});
 }
 if(uses.size!==M.edges.size)return bad('edge outside shell');
 const adj=new Map(faces.map(f=>[f.face,[]]));
 for(const L of uses.values()){
   if(L.length!==2||L[0][0]===L[1][0]||L[0][1]===L[1][1])
     return bad('not twice, opposite directions');
   adj.get(L[0][0]).push(L[1][0]);adj.get(L[1][0]).push(L[0][0]);
 }
 const start=faces[0].face, seen=new Set([start]), Q=[start];
 for(let i=0;i<Q.length;i++)for(const f of adj.get(Q[i]))if(!seen.has(f)){seen.add(f);Q.push(f);}
 if(seen.size!==faces.length)return bad('shell disconnected');
 if(points.size-uses.size+faces.length!==2)return bad('Euler mismatch');
 const h=enumerateFacets(points);
 if(!h)return bad('too many vertices for independent hull enumeration');
 facetKeys.sort();
 if(!eq(facetKeys,h.facets))return bad('independent raw hull facet disagreement');
 assert(!eq(facetKeys.slice(1),h.facets));
 return {status:'exact whole selected convex hull',faceCount:faces.length,edgeCount:uses.size,vertexCount:points.size,
         locationTests:locations,strictInteriorSideTests:nonzero,hullTriples:h.triples,degenerateTriples:h.zero,
         hullFacetSetDigest:hash(Buffer.from(JSON.stringify(h.facets))),voidRegions:rv.length,faces:faces.sort((a,b)=>a.face-b.face),
         edgeUseDigest:hash(Buffer.from(JSON.stringify([...uses].sort((a,b)=>a[0]-b[0]))))};
}
const total=[];
for(const[group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
  const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
  if(q.native.bodies!==1){total.push({h,group,code:q.code,config:q.sel.selected,status:'multiple bodies in authority proof'});continue;}
  const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
  total.push({h,group,code:q.code,config:q.sel.selected,configurationEvidence:q.sel.why,...certify(M,N,F,E,V,P)});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(total.sort((a,b)=>a.h.localeCompare(b.h))));
