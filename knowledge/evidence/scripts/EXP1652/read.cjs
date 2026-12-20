'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const Q=new Map(),sha=b=>createHash('sha256').update(b).digest('hex');
for(const q of JSON.parse(fs.readFileSync(PROOF))){
 if(!Q.has(q.h))Q.set(q.h,[]);
 Q.get(q.h).push(q);
}
function sectionProfile(N,index){
 const c=N.get(index);
 if(c?.name!=='B_CURVE')return null;
 const v=N.get(c.values.nurbs)?.values;
 if(!v)return null;
 const controls=N.get(v.bspline_vertices)?.values.vertices,knots=N.get(v.knots)?.values.knots,mult=N.get(v.knot_mult)?.values.mult;
 if(!controls||!knots||!mult)return null;
 return {count:v.n_vertices,dim:v.vertex_dim,degree:v.degree,rational:v.rational,periodic:v.periodic,closed:v.closed,controls,knots,mult};
}
function rawWords(xt,bytes){
 const spans=new Map(xt.spans.filter(s=>/^(EDGE|FACE)\.tolerance$|^BODY\.res_linear$/.test(s.label))
     .map(s=>[s.node+':'+s.label,s]));
 return (n,field)=>{
   const s=spans.get(n.index+':'+n.name+'.'+field);
   if(!s){assert(!Object.hasOwn(n.values,field));return null;}
   assert(s.end-s.start===8&&s.start>=n.start&&s.end<=n.end&&s.value===n.values[field]);
   const b=bytes.subarray(s.start,s.end),le=xt.header.littleEndian;
   const f=le?b.readDoubleLE():b.readDoubleBE();
   assert(s.value===null?f===-3.14158e13:Object.is(f,s.value));
   return {word:(le?Buffer.from(b).reverse():b).toString('hex'),offset:s.start,byteOrder:le?'le':'be',
     shifted:[-4,-2,2,4].filter(t=>s.start+t>=n.start&&s.end+t<=n.end&&bytes.subarray(s.start+t,s.end+t).equals(b))};
 };
}
function faces(N,positive,negative,body,rawWord){
 return [positive,negative].map(f=>{
  const l=N.get(f.values.loop),face=N.get(l?.values.face),s=N.get(face?.values.surface);
  const shells=[N.get(face?.values.shell),N.get(face?.values.front_shell)];
  assert(l?.name==='LOOP'&&face?.name==='FACE'&&shells.some(x=>x?.values.body===body.index)&&s);
  const seen=new Set();let t=l.values.fin;
  while(t&&!seen.has(t)){
   const fin=N.get(t),next=N.get(fin?.values.forward),prev=N.get(fin?.values.backward);
   assert(fin?.name==='FIN'&&fin.values.loop===l.index&&next?.values.backward===t&&prev?.values.forward===t);
   seen.add(t);t=fin.values.forward;
  }
  assert(seen.has(f.index)&&t===l.values.fin);
  let count=0,u=face.values.loop;const visited=new Set();
  for(;u;){
   const p=N.get(u);assert(p?.name==='LOOP'&&p.values.face===face.index&&!visited.has(u));
   count++;visited.add(u);u=p.values.next;
  }
  assert(visited.has(l.index));
  const g=s.values;
  return {fin:f.index,loop:l.index,loopUseCount:seen.size,face:face.index,faceId:face.values.node_id,
          faceLoopCount:count,toleranceWord:rawWord(face,'tolerance'),support:s.index,kind:s.name,sense:[f.values.sense,face.values.sense,s.values.sense],
          geom:s.name==='PLANE'?{p:g.pvec,n:g.normal}:s.name==='SWEPT_SURF'?{direction:g.sweep,scale:g.scale,section:N.get(g.section)?.name??null,sectionId:N.get(g.section)?.values.node_id??null,rawSection:g.section===undefined?null:sectionProfile(N,g.section)}:null};
 });
}
const out=[];
for(const root of [ORI,NET])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=sha(raw),set=Q.get(h);if(!set)continue;
 Q.delete(h);
 const A=L.archive(raw);
 for(const q of set){
  const requested=A.exact('Config-'+q.config+'-Partition')??(q.config===0?A.exact('Partition'):null);assert(requested);
  const cuts=P.sections(A.read(requested),0,{inflate:inflateSync,inflateRaw:inflateRawSync});assert(!cuts.error);
  const section=cuts.out.findIndex(x=>x.kind==='partition');assert(section>=0);
  const bytes=Buffer.from(cuts.out[section].body),x=X.parse(bytes,true);
  assert(!x.error&&x.terminated&&x.consumed===x.total);
  const N=new Map(x.nodes.map(n=>[n.index,n]));
  const candidates=x.nodes.filter(e=>e.name==='EDGE'&&e.values.node_id===q.edge
      &&N.get(e.values.curve)?.name==='B_CURVE'&&N.get(e.values.curve).values.node_id===q.basis);
  assert.equal(candidates.length,1);
  const [e]=candidates,b=N.get(e.values.curve),s=N.get(b.values.nurbs),v=s.values;
  const p=N.get(e.values.fin),o=N.get(p?.values.other),body=N.get(e.values.owner);
  assert(p?.name==='FIN'&&o?.name==='FIN'&&p.values.sense==='+'&&o.values.sense==='-'
    &&o.values.other===p.index&&p.values.edge===e.index&&o.values.edge===e.index&&body?.name==='BODY');
  assert(!p.values.vertex&&!o.values.vertex&&!p.values.curve&&!o.values.curve);
  const control=N.get(v.bspline_vertices),knot=N.get(v.knots),multi=N.get(v.knot_mult);
  assert(v.periodic&&v.degree===q.degree&&v.rational===q.rational&&control?.name==='BSPLINE_VERTICES'&&
    knot?.name==='KNOT_SET'&&multi?.name==='KNOT_MULT');
  const rawWord=rawWords(x,bytes);
  out.push({...q,section,primaryDigest:sha(bytes),rawEdge:e.index,body:body.index,
    member:L.bodies(x).find(x=>x.ptr===body.index)?.member??null,basisSense:b.values.sense,edgeToleranceWord:rawWord(e,'tolerance'),bodyResolutionWord:rawWord(body,'res_linear'),vertexPointers:[p.values.vertex,o.values.vertex],
    fs:faces(N,p,o,body,rawWord),closed:v.closed,degree:v.degree,count:v.n_vertices,dim:v.vertex_dim,
    knots:knot.values.knots,mult:multi.values.mult,controls:control.values.vertices});
 }
}
assert(Q.size===0&&out.length===12);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));
