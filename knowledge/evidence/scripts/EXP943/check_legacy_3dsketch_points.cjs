'use strict';

// EXP-943. Check saved 3D sketch coordinates and separate positional slots from identifiers.
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto'),assert=require('node:assert/strict');
const [root,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const h='300f9732b9e3cb01531e721c620e079c68397c9f144c9dd9bc332d74bc7ff677';
let raw=null;
for(const folder of ['new','online','original']){
 const d=p.join(root,'test files '+folder);
 for(const rel of fs.readdirSync(d,{recursive:true})){
  if(!rel.toLowerCase().endsWith('.sldprt'))continue;
  const b=fs.readFileSync(p.join(d,rel));if(createHash('sha256').update(b).digest('hex')===h)raw=b;
 }
}
assert(raw);
const S=P.streams(raw),mark=Buffer.concat([Buffer.alloc(8,255),Buffer.from('000080bf','hex')]);
const out=[],copies=[];
for(const config of [0,1]){
 const b=Buffer.from(S['Config-'+config+'-ResolvedFeatures']),begin=195283+config*2694;
 const head=begin-21,tag=b.readUInt16LE(head),count=b.readUInt32LE(head+2);
 assert(tag>=0x8000&&count===52&&b.readUInt16LE(head+6)===0);
 const pts=[];
 for(let a=begin;a<begin+8300&&pts.length<count;a=b.indexOf(mark,a+1)){
  if(a<0)break;
  assert(b.subarray(a,a+12).equals(mark));
  assert(pts.length===0||[158,168].includes(a-pts.at(-1).a));
  assert.equal(b.readDoubleLE(a+43),1);
  const id=b.readUInt32LE(a-9),role=b.readUInt32LE(a-13),
   p=Array.from({length:3},(_,i)=>b.readDoubleLE(a+53+i*8));
  assert(p.every(Number.isFinite));
  pts.push({i:pts.length,a,id,role,p});
 }
 assert.equal(pts.length,count);
 const lastHandle=pts.at(-1).a+81,after=lastHandle+56;
 assert(b.readUInt16LE(lastHandle)>=0x8000&&b.readUInt16LE(lastHandle+2)===9);
 assert.equal(b.readInt32LE(lastHandle+4),-1);assert.equal(b.readUInt32LE(lastHandle+8),0);
 assert.equal(b.readUInt16LE(lastHandle+12),0);assert.equal(b.readInt32LE(lastHandle+16),-2);
 assert.equal(after,203488+2694*config);
 copies.push(Buffer.concat(pts.map(q=>b.subarray(q.a+53,q.a+77))));
 const names=[];
 for(const [label,base]of [['D10',213975],['D18',217350]]){
  const v=base+2694*config,at=v-30,tag=(config?0x81a4:0x81a7);
  assert(b.subarray(at+2,at+12).equals(Buffer.concat([Buffer.from([255,254,255,3]),Buffer.from(label,'utf16le')])));
  assert.equal(b.readUInt16LE(v+43),tag);assert.equal(b.readUInt16LE(v+55),tag);
  const a=b.readUInt16LE(v+45),z=b.readUInt16LE(v+57),d=b.readDoubleLE(v);
  const p=pts[a],q=pts[z],measure=G.dist(p.p,q.p);
  assert(Math.abs(measure-d)<=1e-9);
  const next=pts[a+1]?G.dist(pts[a+1].p,q.p):null;
  const last=pts[a-1]?G.dist(pts[a-1].p,q.p):null;
  names.push({label,scalarOffset:v,pointSlots:[a,z],pointWords:[p.id,q.id],
              metres:d,error:Math.abs(measure-d),nextError:next===null?null:Math.abs(d-next),
              previousError:last===null?null:Math.abs(d-last)});
 }
 const B=P.sections(Buffer.from(S['Config-'+config+'-Partition']),0).out,st=[];
 for(const [j,q]of B.entries()){
  if(q.kind!=='partition')continue;
  const N=XT.parse(Buffer.from(q.body),true);
  assert(!N.error);
  st.push({id:'final',j,model:build(N)});
  if(B[j+1]?.kind==='deltas'){
   const d=delta(Buffer.from(B[j+1].body),{bytes:Buffer.from(q.body),parsed:N},XT,(g,live)=>{
    st.push({id:g.id,j,model:build({...N,nodes:[...live.values()]})});
   });
   assert(!d.error&&!Object.keys(d.mismatch??{}).length);
  }
 }
 const res=[];
 for(const q of pts){
  const R=[];let moved=false;
  for(const k of st){
   const Q=[...k.model.vertices],shift=G.add(q.p,[10e-6,0,0]);
   moved ||= Q.some(([,n])=>G.dist(n.p,shift)<=1e-9);
   const v=Q.flatMap(([i,n])=>G.dist(n.p,q.p)<=1e-9?[{i,error:G.dist(n.p,q.p)}]:[]);
   if(v.length)R.push({state:k.id,part:k.j,vertices:v});
  }
  res.push({i:q.i,id:q.id,role:q.role,start:q.a-13,offset:q.a+53,zeros:q.p.every(x=>x===0),moved,matches:R});
 }
 const matched=res.filter(r=>!r.zeros&&r.matches.length);
 assert.equal(matched.length,20);assert(matched.every(r=>!r.moved));
 assert(res.every(r=>r.matches.every(s=>s.vertices.every(q=>q.i!==r.id))));
 out.push({file:h,config,stream:config===0?24:38,head,count,lastHandle,after,states:st.length,names,rows:res});
}
assert(copies[0].equals(copies[1]));
console.log(JSON.stringify(out,null,2));
