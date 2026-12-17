'use strict';
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto');
const source=p.resolve(process.argv[2]);
const P=require(p.join(source,'src/parasolid/partition')), {parse}=require(p.join(source,'src/parasolid/xt'));
const {topology}=require(p.join(source,'src/parasolid/topology'));
const sample = new Set(['6ccc1814','a0ab30c8','1e794aad','3e41786b','691c128c','0e58185e','6662835c']);
const out={};
for(const dir of process.argv.slice(3)){
 for(const rel of fs.readdirSync(dir,{recursive:true})){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),sha=crypto.createHash('sha256').update(bytes).digest('hex').slice(0,8);
  if(!sample.has(sha)||out[sha])continue;
  const all=P.streams(bytes);
  let rr=[];
  for(const plan of P.survey(bytes,all)){
   if(!/Partition$/.test(plan.stream))continue;
   const w=P.sections(all[plan.stream],plan.prefix,undefined);
   for(const entry of w.out){
    const r=parse(entry.body,true);
    if(r.error||!r.nodes.some(n=>n.type===14))continue;
    const nodes=new Map(r.nodes.map(n=>[n.index,n])),edges=new Map(),vf=new Map();
    for(const fin of r.nodes.filter(n=>n.type===17)){
     const edge=nodes.get(fin.values.edge),loop=nodes.get(fin.values.loop),face=nodes.get(loop?.values.face);
     if(!edge||!face||face.type!==14)continue;
     const ef=edges.get(edge.values.node_id)??[new Set(),new Set()];
     ef[0].add(face.values.node_id);ef[1].add(fin.values.vertex);
     edges.set(edge.values.node_id,ef);
     const sv=vf.get(fin.values.vertex)??new Set();sv.add(face.values.node_id);vf.set(fin.values.vertex,sv);
    }
    const ints=[...edges].map(([id,[face,vert]])=>[id,[...face].sort((a,b)=>a-b),[...new Set([...vert].flatMap(v=>[...vf.get(v)??[]]))].sort((a,b)=>a-b)]);
    const faceFromFin = f => nodes.get(nodes.get(f?.values.loop)?.values.face)?.values.node_id;
    const ord = [...nodes.values()].filter(n=>n.type===16).map(n=>{
      const f=nodes.get(n.values.fin),o=nodes.get(f?.values.other);
      const vf1=[...vf.get(f?.values.vertex)??[]];const vf2=[...vf.get(o?.values.vertex)??[]];
      const x=faceFromFin(f), y=faceFromFin(o);
      const neighbors=['forward','backward'].map(key=>faceFromFin(nodes.get(nodes.get(f?.values[key])?.values.other)));
      const opposite=['forward','backward'].map(key=>faceFromFin(nodes.get(nodes.get(o?.values[key])?.values.other)));
      return [n.values.node_id,x,y,vf1,vf2,neighbors,opposite];
    });
    rr.push({stream:plan.stream,offset:entry.start,nodes:r.nodes.filter(n=>n.type===14||n.type===16).map(n=>[n.index,n.values.node_id,n.type]),incidence:ints,ordered:ord,errors:topology(r).errors.length});
   }
  }
  out[sha]=rr;
 }
}
console.log(JSON.stringify(out));
