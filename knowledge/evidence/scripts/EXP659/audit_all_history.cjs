'use strict';
// Compare live native snapshots after both mandatory and optional history transitions.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const xt=require(path.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(path.join(reader,'src/parasolid/partition.js'));
const {topology}=require(path.join(reader,'src/parasolid/topology.js'));
const {build}=require(path.join(reader,'src/brep/native.js'));
const {delta}=require('./delta_with_forks.cjs');
const total={}, by={}, reasons={}, rows=[], seen=new Set(), wantedNames=new Set();
const add=(o,k,n=1)=>{o[k]=(o[k]??0)+n;};
const caseReason=s=>String(s).replace(/-?\d+/g,'N').replace(/ at N.*/,'');
const only=(process.env.ONLY_PARTS??'').split(',').filter(Boolean);
for(const file of fs.readdirSync(maps).filter(x=>x.endsWith('.json.gz'))){
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,file))));
 if((!only.length||only.some(d=>file.startsWith(d)))&&ix.streams.some(s=>s.parts.some(x=>x.kind==='deltas')))
   wantedNames.add(file.slice(0,64));
}
for(const folder of ['test files new','test files original','test files online']){
 const a=path.join(root,folder);
 for(const file of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(path.join(a,file)), h=createHash('sha256').update(bytes).digest('hex');
  if(seen.has(h)||!wantedNames.has(h))continue;seen.add(h);
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))), all=streams(bytes);
  const g=by[ix.version]??={};
  for(const q of [total,g])add(q,'parts');
  for(const s of ix.streams){
   const indices=s.parts.map((x,j)=>x.kind==='deltas'?j:null).filter(x=>x!==null);
   if(!indices.length)continue;
   const history=sections(all[s.name],0).out;
   for(const j of indices){
    const d=history[j], a=history[j-1];
    for(const q of [total,g])add(q,'advertisedDeltas');
    if(!a||!d||d.kind!=='deltas'){for(const q of [total,g])add(q,'missingSection');continue;}
    const base={bytes:Buffer.from(a.body),parsed:xt.parse(a.body,true)};
    if(base.parsed.error){for(const q of [total,g])add(q,'baseReadErrors');continue;}
    const traces=[];
    function audit(stage, nodes){
      const exists=Array.from(nodes.values()), t={...base.parsed,nodes:exists};
      const category=stage?(stage.header[4]?'fork':'history'):'base';
      const misses=[];
      let shape, graph;
      try{graph=topology(t);misses.push(...graph.errors.map(caseReason));}
      catch(e){misses.push(caseReason(e.message));}
      const counts=exists.filter(x=>x.type===12).length;
      if(!misses.length&&counts){
       try{shape=build(t);}
       catch(e){misses.push(caseReason(e.message));}
      }
      for(const q of [total,g]){
       add(q,category+'States');add(q,category+'WithNativeBody',Number(counts>0));
       if(misses.length)add(q,category+'WithErrors');
       if(shape)add(q,category+'Built');
      }
      for(const why of new Set(misses))add(reasons,category+':'+why);
      if(misses.length||counts>0)traces.push([stage?.id??null,counts,shape?.bodies.length??null,shape?.faces.length??null,misses]);
    }
    audit(null,new Map(base.parsed.nodes.map(n=>[n.index,n])));
    const out=delta(Buffer.from(d.body),base,xt,audit);
    for(const q of [total,g]){
     if(out.error)add(q,'deltaSyntaxErrors');
     if(Object.keys(out.mismatch??{}).length)add(q,'deltaReferenceErrors');
     add(q,'wideValues',out.wide??0);
     if(out.maxForkDepth)add(q,'branchDeltas');
     q.deepestFork=Math.max(q.deepestFork??0,out.maxForkDepth??0);
    }
    rows.push([h.slice(0,8),s.id,ix.version,j,out.visited??0,out.maxForkDepth??0,out.error?caseReason(out.error):null,out.mismatch??null,traces]);
   }
  }
 }
}
total.advertisedParts=wantedNames.size;
console.log(JSON.stringify({total,by,reasons,rows:rows.sort()},null,2));
