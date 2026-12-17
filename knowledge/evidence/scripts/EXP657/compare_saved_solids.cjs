'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,owner]=process.argv.slice(2).map(x=>path.resolve(x));
const xt=require(path.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(path.join(reader,'src/parasolid/partition.js'));
const {topology}=require(path.join(reader,'src/parasolid/topology.js'));
const {build}=require(path.join(reader,'src/brep/native.js'));
const {readBrep}=require(path.join(reader,'src/step/read.js'));
const {delta}=require('./delta_values.cjs');
const source=new Map(JSON.parse(fs.readFileSync(owner,'utf8')).rows.map(r=>[r[0]+':'+r[1],r]));
const T=1e-9,U=1e-11;
const sub=(a,b)=>a.map((x,j)=>x-b[j]),dot=(a,b)=>a.reduce((n,x,j)=>n+x*b[j],0);
const near=(a,b)=>Math.hypot(...sub(a,b))<=T, parallel=(a,b)=>Math.abs(Math.abs(dot(a,b))-1)<=U;
const hash=x=>createHash('sha256').update(x).digest('hex');
function surfaces(a,b){
 if(a.type!==b.type)return false;
 if(a.type==='plane')return parallel(a.n,b.n)&&Math.abs(dot(sub(a.p,b.p),a.n))<=T;
 if(a.type==='cylinder'){
  const d=sub(a.p,b.p),h=dot(d,a.a);
  return parallel(a.a,b.a)&&Math.abs(a.r-b.r)<=T&&Math.hypot(...d.map((x,j)=>x-h*a.a[j]))<=T;
 }
 if(a.type==='sphere')return near(a.c,b.c)&&Math.abs(a.r-b.r)<=T;
 return false;
}
function unwrap(c){while(c.type==='trimmed')c=c.basis;return c;}
function edge(model,id){
 const e=model.edges.get(id);if(!e)return null;
 const c=unwrap(e.curve),v=e.v?e.v.map(x=>model.vertices.get(x)?.p):[];
 if(v.some(x=>!x))return null;
 if(c.type==='circle'&&v.length===2&&!near(v[0],v[1]))return null; // Partial trimmed arcs are outside this test.
 if(c.type==='line'&&v.length!==2)return null;
 return {c,v};
}
function sameEdge(a,b){
 if(!a||!b||a.c.type!==b.c.type)return false;
 if(a.c.type==='circle')return near(a.c.c,b.c.c)&&parallel(a.c.n,b.c.n)&&Math.abs(a.c.r-b.c.r)<=T;
 if(a.c.type==='line')return near(a.v[0],b.v[0])&&near(a.v[1],b.v[1])||near(a.v[0],b.v[1])&&near(a.v[1],b.v[0]);
 return false;
}
function loop(a,b){
 if(a.length!==b.length||!a.length)return false;
 return a.some((_,offset)=>[1,-1].some(step=>a.every((x,j)=>sameEdge(x,b[(offset+step*j+a.length)%a.length]))));
}
function inject(a,b,cmp){
 const used=new Set();
 function f(i){
  if(i===a.length)return true;
  for(let j=0;j<b.length;j++)if(!used.has(j)&&cmp(a[i],b[j])){
   used.add(j);
   if(f(i+1))return true;
   used.delete(j);
  }
  return false;
 }
 return a.length===b.length&&f(0);
}
function shape(model,step){
 if(model.faces.length!==step.faces.length||!model.faces.length)return false;
 return inject(model.faces,step.faces,(a,b)=>{
  if(!surfaces(a.surface,b.surface)||a.loops.length!==b.loops.length)return false;
  const loopList=(m,f)=>f.loops.map(l=>l.coedges.map(x=>edge(m,x.edge)));
  return inject(loopList(model,a),loopList(step,b),loop);
 });
}
const ref=[], candidates=[], seen=new Set();
for(const dir of ['test files new','test files original','test files online']){
 const a=path.join(root,dir);
 for(const file of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const model=path.join(a,file), bytes=fs.readFileSync(model),h=hash(bytes),d=h.slice(0,8);
  if(seen.has(d))continue;seen.add(d);
  const step=model.replace(/[^/]+$/,'model.step');
  if(fs.existsSync(step)){
   const text=fs.readFileSync(step,'utf8');
   try{const geom=readBrep(text);ref.push([d,hash(text).slice(0,12),geom]);}catch{}
  }
  if([...source.keys()].some(x=>x.startsWith(d+':')))candidates.push([d,h,bytes]);
 }
}
const rows=[], counts={referenceSteps:ref.length};
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const [d,h,bytes] of candidates){
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),all=streams(bytes);
 for(const s of ix.streams){
  const q=source.get(d+':'+s.id);
  if(!q)continue;
  const raw=all[s.name.replace(/-ResolvedFeatures$/i,'-Partition')];
  if(!raw)continue;
  const [a,b]=sections(raw,0).out;
  if(!a||!b)continue;
  const base={bytes:Buffer.from(a.body),parsed:xt.parse(a.body,true)}, traces=[];
  function compare(stage,live){
   const t={...base.parsed,nodes:[...live.values()]};
   const topo=topology(t);
   if(topo.errors.length){traces.push([stage,live.size,topo.errors.length]);return;}
   let M;
   try {M=build(t);}catch{traces.push([stage,live.size,null]);return;}
   const positive=ref.filter(([, ,S])=>shape(M,S)).map(([part,step])=>[part,step]);
   traces.push([stage,live.size,0,M.bodies.length,M.faces.length,positive]);
  }
  compare('base',new Map(base.parsed.nodes.map(x=>[x.index,x])));
  const out=delta(Buffer.from(b.body),base,xt,(stage,live)=>compare(stage.id,live));
  if(out.error||Object.keys(out.mismatch).length)add('deltaStopped');
  add('filesChecked');
  const first=traces[1];
  if(first?.[5]?.length)add('earlierShapeMatchesExistingSTEP');
  if(first?.[5]?.some(x=>x[0]!==d))add('earlierShapeMatchesOtherPartSTEP');
  if(first?.[5]?.some(x=>x[0]===d))add('earlierShapeMatchesFilletSTEP');
  rows.push([d,s.id,ix.version,traces]);
 }
}
console.log(JSON.stringify({counts,rows:rows.sort()},null,2));
