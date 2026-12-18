'use strict';
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto'),z=require('node:zlib');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {volume}=require(reader+'/src/brep/volume'),G=require(reader+'/src/geom/eval');
const {interval,inside}=require(reader+'/src/brep/compare');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const archive=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP906/read_sheet_body_lists.py'),root,maps]));
const q=archive.lists.find(x=>x.file.startsWith('16cf9b74'));
const parent=q.rows.find(x=>x.owner===229),baseAtom=102;
assert.equal(parent.atom,108);
assert.deepEqual(parent.parents,[102,104,105,106,107]);
const wanted=new Set([5645,4058,3295,3264]),states=new Map(),T=1e-9;
let declaration;
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file))continue;
 const raw=fs.readFileSync(p.join(root,file)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(sha!==q.file)continue;
 const streams=P.streams(raw);
 const indexes=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 const key=indexes.streams[q.stream].name;
 const bytesRF=Buffer.from(streams[key]),type=Buffer.from('moCombineBodies_c','ascii');
 const tag=166390,feature=tag+6+type.length;
 assert.deepEqual([bytesRF.readUInt16LE(tag),bytesRF.readUInt16LE(tag+2),bytesRF.readUInt16LE(tag+4)],
    [0xffff,1,type.length]);
 assert(bytesRF.subarray(tag+6,feature).equals(type));
 assert.deepEqual([...bytesRF.subarray(feature+2,feature+5)],[255,254,255]);
 const n=bytesRF[feature+5],ownerAt=feature+6+2*n+8;
 assert(n>0&&n<255);
 assert.equal(bytesRF.readUInt32LE(ownerAt),parent.owner);
 declaration={tag,feature,ownerAt,owner:parent.owner};
 const b=streams[key.replace(/-ResolvedFeatures$/,'-Partition')];
 const pieces=P.sections(b,0).out,[head,changes]=pieces;
 const bytes=Buffer.from(head.body),parsed=X.parse(bytes,true);
 const d=delta(Buffer.from(changes.body),{bytes,parsed},X,(g,L)=>{
  if(!wanted.has(g.id))return;
  const X={...parsed,nodes:[...L.values()]};
  if(topology(X).errors.length)throw Error('topology');
  const N=new Map(X.nodes.map(n=>[n.index,n])),M=build(X),atoms=new Map();
  for(const n of X.nodes.filter(n=>n.type===81&&N.get(n.values.owner)?.type===12)){
   const label=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
   if(label!=='ATOM_ID_2001')continue;
   const values=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(values.length===1)atoms.set(n.values.owner,values[0]);
  }
  const groups=[];
  for(const [body,atom] of atoms){
   const faces=M.faces.filter(f=>f.body===body),edgeSet=new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
   if(!faces.length)continue;
   const edges=new Map([...edgeSet].map(i=>[i,M.edges.get(i)]));
   const vSet=new Set([...edges.values()].flatMap(e=>e.v??[]));
   const vertices=new Map([...vSet].map(i=>[i,M.vertices.get(i)]));
   const B={...M,faces,edges,vertices,bodies:M.bodies.filter(b=>b.id===body)};
   const vols=[{segments:64},{segments:128},{segments:128,origin:[1,1,1]}].map(op=>volume(B,op));
   groups.push({body,atom,faces,edges,vertices,vols});
  }
  states.set(g.id,{next:g.to,groups});
 });
 if(d.error)throw Error(d.error);
 break;
}
function carrier(a,b,shift){
 if(a.type!==b.type)return false;
 const q=b.p?G.add(b.p,shift):null;
 if(a.type==='plane')return Math.abs(G.dot(a.n,b.n))>1-1e-12&&Math.abs(G.dot(G.sub(a.p,q),a.n))<T;
 if(a.type==='cylinder')return Math.abs(a.r-b.r)<T&&Math.abs(G.dot(a.a,b.a))>1-1e-12&&
  G.norm(G.cross(G.sub(a.p,q),a.a))<T;
 return false;
}
const dest=states.get(5645),src=states.get(dest.next);
assert.equal(dest.next,4058);
assert.deepEqual(src.groups.map(b=>b.atom).sort((a,b)=>a-b),parent.parents);
assert.deepEqual(dest.groups.map(b=>b.atom),[parent.atom]);
assert.deepEqual(states.get(3295).groups.map(b=>b.atom).sort((a,b)=>a-b),[102,103]);
assert.deepEqual(states.get(3264).groups.map(b=>b.atom),[102]);
const dist=(a,b,t)=>G.dist(a,G.add(b,t));
const zero=[0,0,0],offset=[1e-6,2e-6,3e-6];
const {faces,vertices}=dest.groups.find(q=>q.atom===parent.atom);
const cases=src.groups.map(src=>({body:src.body,atom:src.atom,faces:src.faces.length,vertices:src.vertices.size,vols:src.vols,
 planes:src.faces.filter(f=>f.surface.type==='plane').length,cylinders:src.faces.filter(f=>f.surface.type==='cylinder').length,
 faceHits:src.faces.filter(f=>faces.some(g=>carrier(f.surface,g.surface,zero))).length,
 wrongFaceHits:src.faces.filter(f=>faces.some(g=>carrier(f.surface,g.surface,offset))).length,
 hits:[...src.vertices.values()].filter(v=>[...vertices.values()].some(w=>dist(v.p,w.p,zero)<T)).length,
 wrongHits:[...src.vertices.values()].filter(v=>[...vertices.values()].some(w=>dist(v.p,w.p,offset)<T)).length}));
const from=src.groups.flatMap(q=>[...q.vertices.values()]);
const extra=[...vertices.values()].filter(v=>from.every(w=>dist(v.p,w.p,zero)>=T));
function witnesses(point){
 const details=[];
 for(const q of src.groups){
  const F=q.faces.filter(f=>['plane','cylinder'].includes(f.surface.type)&&Math.abs(G.surfaceDistance(f.surface,point).d)<T);
  const E=[...q.edges.values()].filter(e=>{
   const I=interval(e,q.vertices),r=G.curveProject(I.c,point);
   return r.d<T&&inside(I,r.t,1e-9);
  });
  if(F.length||E.length)details.push({atom:q.atom,faces:F.map(f=>f.id),edges:E.map(e=>[e.id,e.curve.type,e.v?.length,interval(e,q.vertices).c.type])});
 }
 return details;
}
const intersections=extra.map(v=>({vertex:v.id,witnesses:witnesses(v.p),shifted:witnesses(G.add(v.p,offset))}));
function predict(radiusShift,needFinite){
 const base=src.groups.find(q=>q.atom===baseAtom);
 const circles=[...base.edges.values()].filter(e=>e.curve?.type==='circle');
 const ans=[];
 for(const q of src.groups.filter(q=>q.atom!==baseAtom))for(const e of q.edges.values()){
  if(e.curve?.type!=='line'||e.v?.length!==2)continue;
  const [a,b]=e.v.map(i=>q.vertices.get(i).p),d=G.sub(b,a),L=G.norm(d),u=G.mul(d,1/L);
  for(const ce of circles){
   const {c,n,r}=ce.curve,R=r+radiusShift,w=G.sub(a,c),co=G.dot(u,n),plane=G.dot(w,n);
   let hits=[];
   if(Math.abs(co)>1e-12){hits=[-plane/co];}
   else if(Math.abs(plane)<=T){
    const z=-G.dot(w,u),q=G.add(w,G.mul(u,z));
    const h=R*R-G.dot(q,q);
    if(h>=0){const v=Math.sqrt(h);hits=[z-v,z+v];}
   }
   for(const t of hits){
    if(needFinite&&(t< -T||t>L+T))continue;
    const P=G.add(a,G.mul(u,t)),v=G.sub(P,c),radial=Math.abs(G.norm(v)-R),height=Math.abs(G.dot(v,n));
    if(radial>T||height>T)continue;
    if(!inside(interval(ce,base.vertices),G.curveProject(ce.curve,P).t,1e-9))continue;
    ans.push({circle:ce.id,line:e.id,atom:q.atom,P,radial,height,coplanar:Math.abs(co)<=1e-12,interior:t>T&&t<L-T});
   }
  }
 }
 return ans;
}
function check(predictions){
 return predictions.map(({P,...x})=>{
  const near=[...extra].map(t=>[t.id,G.dist(t.p,P)]).sort((a,b)=>a[1]-b[1])[0];
  const twins=extra.filter(t=>G.dist(t.p,P)<=T).length;
  return {...x,nearest:near,atTolerance:twins};
 });
}
const predictions=check(predict(0,true)),radiusPerturbed=check(predict(1e-6,true)),infiniteLines=check(predict(0,false));
assert.equal(cases.reduce((a,b)=>a+b.hits,0),88);
assert.equal(cases.reduce((a,b)=>a+b.wrongHits,0),0);
assert.equal(extra.length,16);
assert.equal(predictions.length,16);
assert(predictions.every(p=>p.atTolerance===1&&p.interior&&p.coplanar));
assert.equal(new Set(predictions.map(p=>p.nearest[0])).size,16);
assert(radiusPerturbed.every(p=>p.atTolerance===0));
assert.equal(infiniteLines.length,80);
assert.equal(infiniteLines.filter(p=>p.atTolerance===1).length,32);
const sorted=Object.fromEntries([...states].map(([s,o])=>[s,{next:o.next,bodies:o.groups.map(q=>({body:q.body,atom:q.atom,faces:q.faces.length,vertices:q.vertices.size,vols:q.vols}))}]));
console.log(JSON.stringify({file:q.file,stream:q.stream,declaration,targetAtom:parent.atom,sourceAtoms:parent.parents,atMetres:T,sorted,cases,intersections,predictions,radiusPerturbed,infiniteLines},null,2));
