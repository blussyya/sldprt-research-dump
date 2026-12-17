'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const dir=path.resolve(process.argv[2]);
const P=require(path.join(dir,'src/parasolid/partition')),N=require(path.join(dir,'src/brep/native')),D=require(path.join(dir,'src/display'));
const hash=p=>crypto.createHash('sha256').update(p).digest('hex');
function key(f,i) {
 const r=Buffer.alloc(12);
 for(let j=0;j<3;j++) {
  const v=f.vertices[3*i+j];r.writeFloatLE(v===0?0:v,j*4);
 }
 return r.toString('hex');
}
function mesh(raw) {
 const vertices=new Set(),triangles=new Map(),orientations=new Map(),edges=new Map(),incident=new Map();
 const Df=D.parseSLDPRT(raw,zlib.inflateRawSync,zlib.inflateSync).faces;
 const put=(map,k)=>map.set(k,(map.get(k)??0)+1);
 let degenerates=0;
 for(const f of Df){
  const V=Array.from({length:f.vertexCount},(_,i)=>key(f,i));
  for(const p of V)vertices.add(p);
  for(let i=0;i<f.triangleIndices.length;i+=3){
   const t=Array.from(f.triangleIndices.slice(i,i+3),j=>V[j]);
   let k=t.slice().sort().join(':');
   put(triangles,k);
   const o=t.map((_,j)=>[t[j],t[(j+1)%3],t[(j+2)%3]].join(':')).sort()[0];
   put(orientations,o);
   if(new Set(t).size!==3)degenerates++;
   for(let j=0;j<3;j++){
    const e=[t[j],t[(j+1)%3]].sort().join(':');
    put(edges,e);
    if(!incident.has(e))incident.set(e,new Set());
    incident.get(e).add(t[(j+2)%3]);
   }
  }
 }
 return {vertices,triangles,orientations,edges,incident,degenerates};
}
function snapshot(m){
 return {
  surf:m.faces.map(f=>f.surface),
  vertices:[...m.vertices.values()],
  edges:[...m.edges.values()],
  loops:m.faces.map(f=>f.loops),
  faces:m.faces.map(({surface,loops,...f})=>f),bodies:m.bodies
 };
}
function diff(a,b,path=[],r=[]){
 if(Object.is(a,b))return r;
 if(a!=null&&b!=null&&typeof a==='object'&&typeof b==='object'){
  for(const k of new Set([...Object.keys(a),...Object.keys(b)]))diff(a[k],b[k],[...path,k],r);
 }else r.push([path.join('/'),a,b]);
 return r;
}
const equal=(a,b)=>[...a.keys()].every(k=>b.has(k))&&a.size===b.size;
const total=m=>[...m.values()].reduce((s,x)=>s+x,0);
const intersection=(a,b)=>[...a].reduce((s,[k,n])=>s+Math.min(n,b.get(k)??0),0);
const omitted=(a,b)=>new Set([...a.keys()].filter(k=>!b.has(k)));
for(let i=3;i<process.argv.length;i+=2){
 const pair=process.argv.slice(i,i+2).map(f=>{
  const r=fs.readFileSync(f),p=P.readBody(r),m=N.build(p.parsed);
  return {snapshot:snapshot(m),mesh:mesh(r),hash:hash(r),schema:p.parsed.header.schema};
 });
 const [A,B]=pair.map(x=>x.mesh);
 const header=pair.map(({mesh,snapshot,...r})=>r);
 const connects=(T,E)=>{
  let n=0;
  for(const key of T){
   const t=key.split(':');
   if(t.some((x,k)=>E.has([x,t[(k+1)%3]].sort().join(':'))))n++;
  }
  return n;
 };
 const changes=[omitted(A.triangles,B.triangles),omitted(B.triangles,A.triangles)];
 const es=[omitted(A.edges,B.edges),omitted(B.edges,A.edges)];
 const edgeChangeHits=changes.map((t,j)=>connects(t,es[j]));
 const flips=es.map((pool,j)=>{
  const [a,b]=j===0?[A,B]:[B,A];
  return [...pool].filter(e=>{
   const points=a.incident.get(e),old=e.split(':');
   if(a.edges.get(e)!==2||points.size!==2||new Set([...points,...old]).size!==4)return false;
   const f=[...points].sort().join(':'),q=b.incident.get(f);
   return es[1-j].has(f)&&b.edges.get(f)===2&&q.size===2&&old.every(x=>q.has(x));
  }).length;
 });
 const delta=diff(...pair.map(x=>x.snapshot));
 const counts={};
 for(const [path,a,b] of delta){const k=path.split('/').filter(x=>!/^[0-9]+$/.test(x)).join('/');counts[k]=(counts[k]??0)+1;}
 console.log(JSON.stringify({header,nativeCounts:pair.map(x=>Object.fromEntries(Object.entries(x.snapshot).map(([k,v])=>[k,v.length]))),
  nativeDiff:counts,
  vertices:[A.vertices.size,B.vertices.size],sameVertices:equal(A.vertices,B.vertices),
  triangles:[total(A.triangles),total(B.triangles)],sharedTriangles:intersection(A.triangles,B.triangles),sameOrientation:intersection(A.orientations,B.orientations),
  edges:[A.edges.size,B.edges.size],edgeDiff:[es[0].size,es[1].size],edgeChangeHits,flips,degenerate:[A.degenerates,B.degenerates]}));
}
