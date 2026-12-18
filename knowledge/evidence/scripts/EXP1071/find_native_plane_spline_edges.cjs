'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history'),{build}=require(reader+'/src/brep/native');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const successes=[],kinds={},sharedCurves={};
let checked=0,edges=0,unread=0;
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 checked++;
 try{
  const raw=fs.readFileSync(p.join(root,rel)),src=Object.fromEntries(Object.entries(P.streams(raw,codec))
   .filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates)/i.test(k)));
  const hist=H.saved(Object.keys(src),n=>src[n]);
  const q=P.extractPrimary(raw,src,codec);
  if(q.candidates.length!==1&&q.chosenBy!=='Header2')continue;
  const m=build(P.assemble(src,q.name,codec,{}).parsed);
  const groups=new Map();
  for(const f of m.faces)kinds[f.surface.type]=(kinds[f.surface.type]??0)+1;
  for(const f of m.faces)for(const l of f.loops)for(const c of l.coedges){
   if(!groups.has(c.edge))groups.set(c.edge,new Set());
   groups.get(c.edge).add(f.surface.type);
  }
  for(const [i,set]of groups)if(set.has('plane')&&set.has('bspline')){
   const c=m.edges.get(i)?.curve;
   const name=c?.type==='trimmed'?'trimmed:'+c.basis?.type:c?.type??'absent';
   sharedCurves[name]=(sharedCurves[name]??0)+1;
  }
  const lineEdges=[...groups].filter(([i,set])=>{
   const c=m.edges.get(i)?.curve;
   return set.has('plane')&&set.has('bspline')&&(c?.type==='line'||c?.type==='trimmed'&&c.basis?.type==='line');
  }).length;
  if(!lineEdges)continue;
  edges+=lineEdges;
  successes.push({file:createHash('sha256').update(raw).digest('hex'),code:hist.version??hist.history.at(-1)?.version??0,lineEdges});
 }catch(e){unread++;}
 if(successes.length>=28&&edges>=220)break;
}
console.log(JSON.stringify({checked,unread,edges,kinds,sharedCurves,successes},null,1));
