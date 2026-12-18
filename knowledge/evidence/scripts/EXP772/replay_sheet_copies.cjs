'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(x=>p.resolve(x));
const parts=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');

function evaluate(source,nodes,kind,stage){
 const X={...source,nodes};
 if(topology(X).errors.length)throw Error('native history graph');
 const N=new Map(nodes.map(n=>[n.index,n]));
 const attrs=[];
 for(const o of nodes.filter(n=>n.type===81&&N.get(n.values.owner)?.type===12)){
  const def=N.get(o.values.definition);
  const label=N.get(def?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','BODY_MATCH'].includes(label))continue;
  const ints=o.values.fields.flatMap(j=>{
   const f=N.get(j);
   return f?.type===82?Array.from(f.values.values??[]):[];
  });
  attrs.push([o.values.owner,label,ints]);
 }
 const selected=attrs.filter(x=>x[1]==='ATOM_ID_2001'&&x[2].length===1&&[118,119,120,121].includes(x[2][0])).map(x=>x[0]);
 const G=build(X);
 const faces=G.faces.filter(f=>selected.includes(f.body)).map(f=>[f.body,f.displayId,f.sameSense,f.surface.type,
  f.surface,f.loops.map(l=>l.coedges.map(e=>{
  const edge=G.edges.get(e.edge);
  if(!edge)throw Error('missing trim edge');
  return [edge.displayId,e.sense,edge.sameSense,edge.curve.type,edge.curve,edge.v?.map(k=>G.vertices.get(k)?.p??null)??null];
 }))]);
 return [kind,stage,attrs,faces,selected.map(i=>[i,N.get(i).values.body_type])];
}

const out=[];
for(const dir of ['test files original','test files new','test files online']){
 const base=p.join(root,dir);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(base,rel)),sha=createHash('sha256').update(raw).digest('hex');
  if(!sha.startsWith('d0d61cde'))continue;
  const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  if(map.sha!==sha)throw Error('unexpected fixture');
  const all=parts.streams(raw);
  const [s]=map.streams.filter(x=>x.name.endsWith('Config-1-Partition'));
  const units=parts.sections(all[s.name],0).out,runs=[];
  for(let j=0;j<units.length;j++){
   if(units[j].kind!=='partition')continue;
   const b=units[j].body,X=xt.parse(b,true);
   if(X.error)throw Error('native partition');
   runs.push(evaluate(X,X.nodes,'final',null));
   const d=units[j+1];
   if(d?.kind!=='deltas')continue;
   const reply=delta(Buffer.from(d.body),{bytes:Buffer.from(b),parsed:X},xt,(stage,live)=>
      runs.push(evaluate(X,[...live.values()],stage.header[4]?'fork':'main',stage.id)));
   if(reply.error||Object.keys(reply.mismatch??{}).length)throw Error('native history replay');
  }
  out.push([1,runs]);
 }
}
console.log(JSON.stringify({rows:out},null,2));
