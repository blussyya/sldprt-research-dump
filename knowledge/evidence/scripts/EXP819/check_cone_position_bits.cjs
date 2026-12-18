'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto');
const [reader,...files]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition'));
const N=require(p.join(reader,'src/brep/native'));
const D=require(p.join(reader,'src/display'));
const A=1e-5,T=1e-9,TAU=2*Math.PI;
const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((q,x,i)=>q+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const wrap=x=>x-Math.floor((x+1e-7)/TAU)*TAU;

function rotateAngles(n){
 let c=1,s=0;
 const d=TAU/n,ca=Math.cos(d),sa=Math.sin(d);
 return Array.from({length:n},()=>{
  const q=[c,s];
  [c,s]=[c*ca-s*sa,s*ca+c*sa];
  return q;
 });
}

function sumAngles(n){
 let x=0;
 return Array.from({length:n},(_,i)=>{
  const a=i===0?TAU:x;
  x+=TAU/n;
  return [Math.cos(a),Math.sin(a)];
 });
}

function compare(F,C,tip,K){
 const X=C.x,Y=cross(C.n,X),A0=[];
 for(let i=0;i<F.vertexCount;i++){
  const pt=Array.from(F.vertices.slice(3*i,3*i+3)),v=sub(pt,C.c),u=dot(v,X),w=dot(v,Y),h=dot(v,C.n);
  const on=Math.abs(h)<=T&&Math.abs(Math.hypot(u,w)-C.r)<=T;
  A0.push({pt,u:wrap(Math.atan2(w,u)),on,tip:dist(pt,tip)<=T&&Math.abs(h)>T});
 }
 const angles=A0.filter(q=>q.on).map(q=>q.u).sort((a,b)=>a-b);
 const measured=angles.filter((v,i)=>!i||v-angles[i-1]>A),M=measured.length,step=TAU/M;
 const aErr=Math.max(...measured.map((v,i)=>Math.abs(v-i*step)));
 if(M<3||aErr>A)throw Error('not a uniform base ring');
 const kind=A0.some(q=>q.tip)?'cone':'cap',tall=kind==='cone';
 const unique=new Map(),addresses=[];
 for(const q of A0){
  const i=q.on?Math.round(q.u/step):(q.tip?-2:-1);
  if(i>=M||i===-1&&dist(q.pt,C.c)>T)throw Error('unexpected sample off the base ring');
  const old=unique.get(i);
  if(old&&old.some((v,k)=>v!==q.pt[k]))throw Error('a grid address has two stored points');
  unique.set(i,q.pt);addresses.push(i);
 }
 const R=rotateAngles(M),V=sumAngles(M);
 const fromAngles=(U,i)=>i<0?(i===-1?C.c:K):C.c.map((v,k)=>v+C.r*(X[k]*U[i][0]+Y[k]*U[i][1]));
 const casePosition=(U,plainTip=false)=>{
  let hits=0,raw=0,max=0;
  const score=(i,v)=>dist(v,(plainTip&&i===-2?tip:fromAngles(U,i)).map(Math.fround));
  for(const [i,q] of unique){
   const e=score(i,q);hits+=Number(e===0);max=Math.max(e,max);
  }
  for(const [i,v] of A0.entries())raw+=Number(score(addresses[i],v.pt)===0);
  return {distinct:hits,raw,maxMetres:max};
 };
 const U=tall?R:V,shape={kind,sectors:M,distinct:unique.size,raw:A0.length,maxAngleErrorRad:aErr,
           match:casePosition(U),otherAngleRule:casePosition(tall?V:R)};
 if(tall)shape.rawNativeApex=casePosition(U,true);
 const triple=x=>x.map((v,i)=>[v,x[(i+1)%3],x[(i+2)%3]].map(q=>q.join(':')).join('|')).sort()[0];
 const key=x=>x.map(q=>q[0]).sort((a,b)=>a-b).join(':');
 const local=i=>[i,0],found=new Set(),orientation=new Set();
 for(let i=0;i<F.triangleIndices.length;i+=3){
  const t=Array.from(F.triangleIndices.slice(i,i+3),j=>local(addresses[j]));
  found.add(key(t));orientation.add(triple(t));
 }
 shape.triangles=F.triangleIndices.length/3;
 shape.fan=null;
 if(tall||unique.has(-1)){
  const fan=new Set(),orient=new Set(),root=tall?-2:-1;
  for(let i=0;i<M;i++){
   const points=[local(i),local((i+1)%M),local(root)];
   const q=points.map(([i])=>fromAngles(U,i));
   const outward=tall?q[0].map((v,k)=>v-C.c[k]):C.n;
   if(dot(cross(sub(q[1],q[0]),sub(q[2],q[0])),outward)<0)[points[1],points[2]]=[points[2],points[1]];
   fan.add(key(points));orient.add(triple(points));
  }
  shape.fan={matched:[...fan].filter(k=>found.has(k)).length,wound:[...orient].filter(k=>orientation.has(k)).length};
 }
 return shape;
}

function dist(a,b){return Math.hypot(...sub(a,b));}

for(const f of files){
 const raw=fs.readFileSync(f),B=P.readBody(raw),n=N.build(B.parsed),d=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 const cone=n.faces.find(f=>f.surface.type==='cone'),edge=cone.loops.flatMap(L=>L.coedges.map(c=>n.edges.get(c.edge))).find(e=>e.curve.type==='circle');
 const C=edge.curve;
 const tip=n.vertices.get(cone.loops.find(l=>l.vertex).vertex).p;
 const q=B.parsed.nodes.find(x=>x.name==='CONE'&&x.values.node_id===cone.surface.node).values;
 const h=dot(sub(tip,q.pvec),q.axis),r=q.radius+h*q.sin_half_angle/q.cos_half_angle;
 const K=q.pvec.map((v,i)=>v+h*q.axis[i]+r*q.x_axis[i]);
 const D0=d.faces.map(f=>compare(f,C,tip,K));
 const id=crypto.createHash('sha256').update(raw).digest('hex').slice(0,8);
 if(D0.length!==2||D0.some(f=>f.match.distinct!==f.distinct||f.match.raw!==f.raw))
  throw Error('missing complete side and cap position matches in '+id);
 if(D0.some(f=>f.fan&&f.fan.wound!==f.triangles))throw Error('fan winding did not match in '+id);
 console.log(JSON.stringify({file:id,schema:B.parsed.header.schema,apexResidualMetres:Math.abs(r),faces:D0}));
}
