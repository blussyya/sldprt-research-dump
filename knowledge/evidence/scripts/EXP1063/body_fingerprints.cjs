'use strict';
const {createHash}=require('node:crypto');
const hash=b=>createHash('sha256').update(b).digest('hex');
const ser=x=>JSON.stringify(x,(_,q)=>q instanceof Map?[...q]:typeof q==='bigint'?q.toString():Object.is(q,-0)?'negative-zero':q);
function filtered(blocks){
 return Object.fromEntries(Object.entries(blocks).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
}
function geometric(M){
 return [[...M.vertices].map(([k,r])=>[k,r.p]), [...M.edges].map(([k,r])=>[k,r.v,r.curve,r.sameSense,r.tolerance,r.pcurves,r.tolerant]),
  M.faces.map(r=>[r.id,r.loops,r.surface,r.sameSense]), M.bodies.map(b=>[b.type,b.regions])];
}
function geometryWithoutIds(M,faceHashes=false){
 const str=x=>JSON.stringify(x,(k,v)=>k==='node'?undefined:Object.is(v,-0)?'negative-zero':v);
 const v=id=>M.vertices.get(id)?.p??null;
 function minRotation(seq){
  let min=null;
  for(let i=0;i<seq.length;i++){
   const b=seq.slice(i).concat(seq.slice(0,i)).join('');
   if(min===null||b<min)min=b;
  }
  return min??'';
 }
 const face=new Map();
 for(const f of M.faces){
  const loops=f.loops.map(l=>{
   if(!l.coedges.length)return str(['point',v(l.vertex)]);
   return minRotation(l.coedges.map(co=>{
    const e=M.edges.get(co.edge);
    return str(['edge',co.sense,e.v?.map(v)??null,e.curve,e.sameSense,e.tolerance,e.pcurves
      .filter(p=>p.face===f.id).map(p=>[p.curve,p.sameSense])]);
   }));
  }).sort();
  face.set(f.id,hash(str([f.surface,f.sameSense,loops])));
 }
 if(faceHashes)return face;
 return M.bodies.map(b=>[
   b.type,b.regions.map(r=>[r.type,r.shells.map(s=>[[...s.faces.map(f=>face.get(f))].sort(),
    [...s.reversed.map(f=>face.get(f))].sort()])])]).sort((a,b)=>str(a).localeCompare(str(b)));
}
function meshes(d){
 const s=createHash('sha256'),n=createHash('sha256'),sorted=[];
 let triangles=0;
 for (const f of d.faces){
  const bytes=Buffer.allocUnsafe(f.triangleIndices.length*12),
        normal=Buffer.allocUnsafe(f.triangleIndices.length*12);
  for(const [i,id]of f.triangleIndices.entries())for(let c=0;c<3;c++){
   bytes.writeFloatLE(f.vertices[id*3+c],12*i+4*c);
   normal.writeFloatLE(f.normals?.[id*3+c]??0,12*i+4*c);
  }
  for(let i=0;i<bytes.length;i+=36){
   const tri=[bytes.subarray(i,i+12),bytes.subarray(i+12,i+24),bytes.subarray(i+24,i+36)].map(x=>x.toString('hex'));
   sorted.push([tri.join(''),tri.slice(1).concat(tri[0]).join(''),[tri[2],...tri.slice(0,2)].join('')].sort()[0]);
  }
  s.update(bytes);n.update(normal);triangles+=f.triangleIndices.length/3;
 }
 return {triangles,faces:d.faces.length,sequence:s.digest('hex'),normal:n.digest('hex'),orientedSet:hash(sorted.sort().join(''))};
}

module.exports={hash,ser,filtered,geometric,geometryWithoutIds,meshes};
