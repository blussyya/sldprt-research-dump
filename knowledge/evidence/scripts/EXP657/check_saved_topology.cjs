'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,owner]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('./delta_values.cjs');
const {execFileSync}=require('node:child_process');
const input=JSON.parse(owner.endsWith('.xz')?execFileSync('xz',['-dc',owner],{maxBuffer:5e6}):fs.readFileSync(owner));
const source=new Map(input.rows?input.rows.map(r=>[r[0]+':'+r[1],r]):input.records
  .filter(r=>r[5].isCentre||r[5].axisOnly).map(r=>[r[0]+':'+r[1],null]));
const counters={},cases=[],seen=new Set();
const add=k=>{counters[k]=(counters[k]??0)+1;};
for(const dir of ['test files new','test files original','test files online']){
 const a=p.join(root,dir);
 for(const file of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(a,file)),h=createHash('sha256').update(bytes).digest('hex'),d=h.slice(0,8);
  if(seen.has(d)||![...source.keys()].some(k=>k.startsWith(d+':')))continue;seen.add(d);
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))), S=streams(bytes);
  for(const s of ix.streams){
   const key=d+':'+s.id;
   if(!source.has(key))continue;
   const q=source.get(key);
   const A=S[s.name.replace(/-ResolvedFeatures$/i,'-Partition')];
   if(!A){add('noPartition');continue;}
   const part=sections(A,0).out;
   const [a,b]=part;
   if(!a||!b){add('noDelta');continue;}
   const base={bytes:Buffer.from(a.body),parsed:xt.parse(a.body,true)};
   if(base.parsed.error){add('baseError');continue;}
   const models=[];
   function model(stage,live){
     const t={...base.parsed,nodes:[...live.values()]};
     const topo=topology(t), D={stage:stage?.id??'base',branch:stage?Boolean(stage.header[4]):null,
       nodes:live.size,errors:topo.errors.map(s=>s.replace(/-?\d+/g,'N')),
       types:t.nodes.reduce((a,x)=>{a[x.name]=(a[x.name]??0)+1;return a;},{})};
     if(q){
      const tag=q[9];
      D.tagCandidates=t.nodes.filter(x=>x.type===16&&(x.index===tag||x.values.node_id===tag||x.values.section_node_id===tag)).map(x=>x.index);
     }
     try{
      const m=build(t);
      D.bodies=m.bodies.length;D.faces=m.faces.length;
      D.edgeCurves=[...m.edges.values()].reduce((a,x)=>{a[x.curve.type]=(a[x.curve.type]??0)+1;return a;},{});
     }catch(e){D.failure=e.message.replace(/\d+/g,'N');}
     models.push(D);
   }
   model(null,new Map(base.parsed.nodes.map(x=>[x.index,x])));
   const out=delta(Buffer.from(b.body),base,xt,(stage,live)=>model(stage,live));
   if(out.error)add('deltaError');
   if(out.mismatch&&Object.keys(out.mismatch).length)add('pointersUnresolved');
   cases.push([d,s.id,ix.version,out.error??null,out.mismatch??null,models,out.wide??0]);
  }
 }
}
console.log(JSON.stringify({counters,cases:cases.sort()},null,2));
