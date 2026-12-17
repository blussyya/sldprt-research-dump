'use strict';
const fs=require('node:fs'), p=require('node:path'), Z=require('node:zlib');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams}=require(p.join(source,'src/parasolid/partition.js'));
const {parse}=require(p.join(source,'src/parasolid/xt.js'));
const {topology}=require(p.join(source,'src/parasolid/topology.js'));
const archive=p.join(__dirname,'../EXP079');
const {Reader}=require(p.join(archive,'archive.js'));
require(p.join(archive,'classes.js'));
const {readConfig0}=require(p.join(archive,'config0.js'));
const I=[[1,0,0],[0,1,0],[0,0,1]], H=b=>createHash('sha256').update(b).digest('hex');

function open(all,name){
 const raw=all[name];
 const b=Buffer.isBuffer(raw)?raw:Buffer.from(raw);
 const legacy=b.readUInt16LE(2)===0xffff;
 const pre={};
 for(const [name,role] of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
  const at=b.indexOf(name);
  if(at<0)continue;
  const code=b.readUInt16LE(at+name.length);
  if(code&0x8000)pre[code&0x7fff]=role;
 }
 const c0=all[name.replace(/-ResolvedFeatures$/,'')];
 if(!legacy||!c0)assert(!legacy,'missing configuration stream');
 const start=legacy?readConfig0(Buffer.from(c0)):null;
 if(legacy)assert(start.end,'configuration archive incomplete');
 const r=new Reader(b,legacy?start.next:b.readUInt32LE(0),pre);
 r.legacy=legacy;r.p=legacy?0:4;
 const count=r.count();
 const tops=[];
 for(let i=0;i<count;i++){
  const o=r.object('top');
  assert(o===null||o.class,'top-level object reference');
  tops.push(o);
 }
 assert(b.length-r.p<=2,'archive bytes remain');
 return {b,tops,r,tail:b.subarray(r.p).toString('hex')};
}

function limits(t,q){
 const m=q.rot??I, vals=[[],[]];
 const dot=(a,b)=>a.reduce((s,e,i)=>s+e*b[i],0);
 const dir=j=>m.map(v=>v[j]);
 for(const n of t.nodes){
  if(n.type===29){
   for(let i=0;i<2;i++)vals[i].push(dot(n.values.pvec,dir(i))+q.v[i]);
  }
 }
 const N=new Map(t.nodes.map(n=>[n.index,n]));
 for(const e of t.nodes.filter(n=>n.type===16)){
  const c=N.get(e.values.curve);
  if(c?.type===30)continue;
  const f=N.get(e.values.fin), o=N.get(f?.values.other);
  assert(c?.type===31&&f&&o&&!f.values.vertex&&!o.values.vertex,'edge is not a line or closed circle');
  for(let i=0;i<2;i++){
   const v=c.values, axis=dir(i), z=dot(axis,v.centre)+q.v[i];
   const r=v.radius*Math.sqrt(Math.max(0,1-dot(axis,v.normal)**2));
   vals[i].push(z+r,z-r);
  }
 }
 assert(vals.every(x=>x.length));
 return vals.flatMap(x=>[Math.max(...x),Math.min(...x)]);
}

function main(){
const stats={}, rows=[], stopped=[], seen=new Set();
const record=(key,n=1)=>{stats[key]=(stats[key]??0)+n;};
for(const dir of ['test files new','test files original']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  if(dir==='test files new'&&!/^(SW2011|SW2022)[/\\]/.test(rel))continue;
  const data=fs.readFileSync(p.join(root,dir,rel)), sha=H(data);
  if(seen.has(sha))continue;seen.add(sha);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  const all=streams(data);
  const s=map.streams.find(x=>x.type==='Config-N-ResolvedFeatures'&&/Config-0-ResolvedFeatures$/.test(x.name));
  if(!s){record('noConfig0ResolvedFeatures');continue;}
  let parsed;
  try{parsed=open(all,s.name);}
  catch(err){record('archiveStopped');stopped.push([sha.slice(0,8),s.id,String(err.message).split(' at ')[0]]);continue;}
  if(parsed.tail){record('archiveTailWord');record('tail.'+parsed.tail);}
  else record('archiveAtEOF');
  const {tops,r,b}=parsed;
  const used=new Set();
  for(const node of tops){
   if(node?.class==='moRefPlane_c'&&node.data?.class==='moFaceRefPlnData_c'){
    const q=node.data;
    record('topLevelPlanes');
    rows.push([sha,s.id,'topLevel',node.at,q.at,q.end,q.ref?.class]);
    used.add(q.at);
   }
   const k=node?.sketch;
   if(k?.class!=='sgSketch'||k.onPlane||!k.facePlane)continue;
   const plane=k.facePlane, q=plane.data;
   assert(plane.class==='moRefPlane_c'&&plane.node?.inline&&q.class==='moFaceRefPlnData_c');
   assert.equal(q.ref.class,'moCompFace_c');
   assert((q.rot??I).flat().every((x,i)=>Math.abs(x-(k.rot??I).flat()[i])<=1e-12));
   assert(q.v.every((x,i)=>Math.abs(x-k.offset[i])<=1e-12));
   const raw=Z.inflateSync(k.parasolid);
   assert.equal(raw.length,k.rawSize);
   const digest=H(raw);
   const cursor=k.parasolid.byteOffset-b.byteOffset;
   const sections=s.parts.filter(x=>x.digest===digest&&x.chunks[0][0]+8===cursor);
   assert.equal(sections.length,1);
   const t=parse(raw,true);
   assert.equal(t.error,null);
   assert.equal(t.nodes.filter(n=>n.type===14).length,1);
   assert.equal(topology(t).errors.length,0);
   const vals=limits(t,q);
   const predicted=[0,2].flatMap(i=>{const d=.05*(vals[i]-vals[i+1]);return [vals[i]+d,vals[i+1]-d];});
   const error=Math.max(...predicted.map((x,i)=>Math.abs(x-q.box[i])));
   assert(error<=1e-9);
   rows.push([sha,s.id,'inlineSketch',node.at,k.at,sections[0].start,sections[0].end,plane.at,q.at,q.end,error]);
   used.add(q.at);
   record('inlineSketchPlanes');record('embeddedBytes',raw.length);
  }
  for(const v of r.objects.values())if(v.class==='moFaceRefPlnData_c'&&!used.has(v.at))record('otherPlaneOwners');
 }
}
process.stdout.write(JSON.stringify({counts:stats,rows,stopped},null,2)+'\n');
}

module.exports={open};
if(require.main===module)main();
