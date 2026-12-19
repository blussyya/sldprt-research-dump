'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history'),{build}=require(reader+'/src/brep/native');
const G=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},seen=new Set(),reports=[],counts={};
const T=2e-8,bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
const key=a=>a.map(x=>Math.fround(x)||0).join(',');
const canon=a=>[...a].sort((x,y)=>x-y).join(',');
const signature=a=>a.map(canon).sort().join('/');
function cycle(m,L){
 if(L.coedges.length!==4)return null;
 const E=L.coedges.map(c=>{
  const e=m.edges.get(c.edge);
  if(!e||e.curve.type!=='line'||!e.v)return null;
  return c.sense?e.v:[e.v[1],e.v[0]];
 });
 if(E.some(x=>x===null)||E.some((e,i)=>e[1]!==E[(i+1)%4][0]))return null;
 const V=E.map(x=>x[0]);
 if(new Set(V).size!==4)return null;
 return V.map(v=>m.vertices.get(v).p);
}
function stableTurns(A,n){
 const signs=A.map((a,i)=>G.dot(n,G.cross(G.sub(A[(i+1)%4],a),G.sub(A[(i+2)%4],A[(i+1)%4]))));
 return signs.every(x=>x>1e-18)||signs.every(x=>x< -1e-18);
}
const area=(A,n)=>A.reduce((s,a,i)=>s+G.dot(n,G.cross(a,A[(i+1)%A.length])),0)/2;
function ring(m,f){
 if(f.surface.type!=='plane'||f.loops.length!==2)return null;
 const n=G.mul(f.surface.n,f.sameSense?1:-1),L=f.loops.map(l=>cycle(m,l));
 if(L.some(x=>!x||!stableTurns(x,n)))return null;
 const A=L.sort((a,b)=>Math.abs(area(b,n))-Math.abs(area(a,n)));
 const [O,I]=A,J=O.map(x=>I.map((y,j)=>[G.dist(x,y),j]).sort((a,b)=>a[0]-b[0]));
 if(J.some(x=>x[1][0]-x[0][0]<=T))return null;
 const pairs=J.map(x=>x[0][1]);
 if(new Set(pairs).size!==4)return null;
 const oldSign=Math.sign(area(O,n));
 if(I.some(x=>O.some((u,j)=>oldSign*G.dot(n,G.cross(G.sub(O[(j+1)%4],u),G.sub(x,u)))<=1e-18)))return null;
 if(!pairs.every((v,j)=>v===(pairs[0]+j)%4)&&!pairs.every((v,j)=>v===(pairs[0]-j+4)%4))return null;
 const I0=pairs.map(j=>I[j]),points=[...O,...I0];
 if(new Set(points.map(key)).size!==8)return null;
 const cells=points.slice(0,4).map((v,i)=>{
  const j=(i+1)%4;
  return [[[i,j,i+4],[i+4,j,j+4]],[[i,j,j+4],[i,j+4,i+4]]];
 });
 const cands=Array.from({length:16},(_,mask)=>signature(cells.flatMap((c,i)=>c[(mask>>i)&1])));
 const direction=O.map((v,i)=>G.dist(v,I0[(i+1)%4])-G.dist(O[(i+1)%4],I0[i]));
 return {face:f.id,cands,points,n,innerShift:pairs[0],innerDirection:pairs[1]===(pairs[0]+1)%4,
         modelKey:points.map(key).sort().join('/'),direction};
}
const cases=new Set(['5001239c','12668ec6','158442be','7fa6934e','a6297b96']);
function nativeTriangles(m,f){
 if(f.surface.type!=='plane')return null;
 if(f.loops.length===1){
  const V=cycle(m,f.loops[0]);
  if(!V||!stableTurns(V,f.surface.n))return null;
  return {family:'quad',points:V,triangles:[[2,3,1],[1,3,0]]};
 }
 const A=ring(m,f);
 if(!A||A.innerDirection)return null;
 const segments=[];
 for(let q=0;q<4;q++){
  const i=(A.innerShift+q)%4,j=(i+1)%4;
  segments.push([i+4,i,j+4],[j+4,i,j]);
 }
 return {family:'rim',points:A.points,triangles:segments};
}
const typed=new DataView(new ArrayBuffer(4));
function bits(x){typed.setFloat32(0,x,true);return typed.getUint32(0,true);}
const cornerKey=a=>a.map(bits).join(':'),
 positionKey=a=>a.map(Math.fround).join(':');
function linkOrder(parsed,model){
 if(model.bodies.length!==1)return null;
 const shells=model.bodies[0].regions.filter(r=>r.type==='solid').flatMap(r=>r.shells).filter(s=>s.faces.length);
 if(shells.length!==1)return null;
 const lookup=new Map(parsed.nodes.map(n=>[n.index,n])),ids=[],visited=new Set(),allowed=new Set(model.faces.map(f=>f.id));
 let at=lookup.get(shells[0].index)?.values.face;
 while(at&&!visited.has(at)){
  const n=lookup.get(at);
  if(n?.type!==14||!allowed.has(n.values.node_id))return null;
  visited.add(at);ids.push(n.values.node_id);at=n.values.next;
 }
 return !at&&ids.length===allowed.size&&new Set(ids).size===ids.length?ids:null;
}
function cyclic(a){
 const q=a.map(positionKey),start=q.indexOf(q.slice().sort()[0]);
 return [q[start],q[(start+1)%3],q[(start+2)%3]].join('/');
}
const setTriangle=a=>a.map(positionKey).sort().join('/');
function binaryTriangles(ref){
 const count=ref.readUInt32LE(80);
 if(ref.length!==84+50*count)throw Error('not a complete binary STL');
 return Array.from({length:count},(_,i)=>{
  const a=84+50*i,read=start=>[0,4,8].map(j=>ref.readFloatLE(a+start+j));
  return {normal:read(0),points:[read(12),read(24),read(36)],attribute:ref.readUInt16LE(a+48)};
 });
}
function payload(triangles,positiveZero){
 const b=Buffer.alloc(4+50*triangles.length);b.writeUInt32LE(triangles.length,0);
 for(const [i,t]of triangles.entries()){
  const [a,c,d]=t,u=G.sub(c,a),v=G.sub(d,a),N=G.unit(G.cross(u,v));
  const n=positiveZero?N.map(x=>x===0?0:x):N;
  for(const [j,value]of [...n,...t.flat()].entries())b.writeFloatLE(value,4+50*i+j*4);
 }
 return b;
}
function countPayloadParts(source,observed){
 if(source.length!==observed.length)return null;
 const r={vertices:0,normals:0,attributes:0};
 for(let i=4;i<source.length;i+=50){
  r.normals+=source.subarray(i,i+12).equals(observed.subarray(i,i+12));
  r.vertices+=source.subarray(i+12,i+48).equals(observed.subarray(i+12,i+48));
  r.attributes+=source.subarray(i+48,i+50).equals(observed.subarray(i+48,i+50));
 }
 return r;
}

function check(raw,h,group,reference){
 if(!cases.has(h.slice(0,8))||!reference)return;
 const all=P.streams(raw,codec);
 const src=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const pick=P.extractPrimary(raw,src,codec);
 const parsed=P.assemble(src,pick.name,codec,{}).parsed,model=build(parsed);
 const ids=linkOrder(parsed,model),faces=new Map(model.faces.map(f=>[f.id,f]));
 if(!ids)return;
 const cast=x=>Math.fround(x*1000);
 const roster=new Map(),fullS=[],quadsOnly=[];
 for(const id of ids){
  const f=faces.get(id),form=nativeTriangles(model,f);
  if(!form)return;
  const pts=form.points.map(a=>a.map(cast)),lookup=new Map(pts.map((a,i)=>[positionKey(a),i]));
  const tris=form.triangles.map(t=>t.map(i=>pts[i]));
  for(const x of tris){fullS.push(x);if(form.family==='quad')quadsOnly.push(x);}
  roster.set(id,{id,form,pts,lookup,tris,n:f.surface.n,p:f.surface.p.map(cast),sense:f.sameSense});
 }
 const exported=binaryTriangles(reference),cc=new Map(),rawBody=reference.subarray(80);
 const bodyPayloads={completeRaw:payload(fullS,false),completePositive:payload(fullS,true),
                     quadsRaw:payload(quadsOnly,false),quadsPositive:payload(quadsOnly,true)};
 const payloadChecks=Object.fromEntries(Object.entries(bodyPayloads).map(([k,v])=>
 [k,{exact:v.equals(rawBody),bytes:v.length,hash:createHash('sha256').update(v).digest('hex'),
     parts:countPayloadParts(v,rawBody)}]));
 const stl=exported.map(e=>{
  const points=e.points,privateKeys=points.map(positionKey),links=[];
  for(let k=0;k<3;k++){
   const sig=[privateKeys[k],privateKeys[(k+1)%3]].sort().join('/');
   cc.set(sig,(cc.get(sig)??0)+1);
  }
  for(const [id,r]of roster)if(privateKeys.every(k=>r.lookup.has(k))){
   const at=r.tris.findIndex(t=>setTriangle(t)===setTriangle(points));
   const cyc=r.tris.findIndex(t=>cyclic(t)===cyclic(points));
   links.push({face:id,tri:at,cyclic:cyc,idx:privateKeys.map(k=>r.lookup.get(k)),family:r.form.family});
  }
  return {links,attribute:e.attribute};
 });
 const stlp=exported.flatMap(s=>s.points.map(positionKey)),N=new Set(fullS.flatMap(t=>t.map(positionKey))),J=new Set(stlp);
 const actual=exported.map(x=>x.points.map(cornerKey).join('/')),fixed=fullS.map(t=>t.map(cornerKey).join('/'));
 reports.push({file:h,group,stlHash:createHash('sha256').update(reference).digest('hex'),nativeIds:ids,
               stlCount:exported.length,nativeCount:fullS.length,stlVertices:J.size,nativeVertices:N.size,
               commonVertices:[...J].filter(k=>N.has(k)).length,singleEdges:[...cc].filter(x=>x[1]===1).length,
               multipleEdges:[...cc].filter(x=>x[1]>2).length,
               linkedOrderEqual:fixed.join('!')===actual.join('!'),
               facesMatch:stl.filter(r=>r.links.length===1).length,
               orientedNativeTriangles:stl.filter(r=>r.links.some(x=>x.cyclic>=0)).length,
               nativeTriangleSets:stl.filter(r=>r.links.some(x=>x.tri>=0)).length,
               headerExcluded:true,payloadChecks,actualPayloadHash:createHash('sha256').update(rawBody).digest('hex'),seq:stl});
}
for(const [j,root]of roots.entries())for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(raw).digest('hex');
 if(seen.has(h))continue;seen.add(h);
 if(cases.has(h.slice(0,8))){const dir=p.dirname(p.join(root,f)),name=p.parse(f).name.toLowerCase()+'.stl';
  const companion=fs.readdirSync(dir).find(x=>x.toLowerCase()===name);
  check(raw,h,j,companion?fs.readFileSync(p.join(dir,companion)):null);}
}
console.log(JSON.stringify({counts,reports:reports.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)},null,1));
