'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(x=>p.resolve(x));
const parts=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const tol=1e-9, axesTol=1e-10;
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const sc=(a,s)=>a.map(x=>x*s);
const norm=a=>Math.hypot(...a);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=a=>sc(a,1/norm(a));
const out=[];
function evaluate(source,live,kind,stage){
 const X={...source,nodes:live};
 if(topology(X).errors.length)return [kind,stage,'bad graph'];
 const G=build(X), N=new Map(live.map(n=>[n.index,n])),groups=[];
 const bodies=live.filter(n=>n.type===12).map(x=>[x.index,x.values.node_id,x.values.attrib_group??null]);
 const target=[];
 for(const f of G.faces){
  if(f.surface.type!=='cylinder')continue;
  const num=f.surface;
  const axis=num.a.find(t=>Math.abs(t)>1e-12)<0?sc(num.a,-1):num.a;
  const q=sub(num.p,sc(axis,dot(num.p,axis)));
  const body=f.body??null;
  if(Math.abs(num.r-.008)<=tol){
   const loops=f.loops.map(l=>l.coedges.map(e=>{
    const edge=G.edges.get(e.edge);
    if(!edge)throw Error('missing cylinder trim edge');
    const pts=edge.v?.map(k=>G.vertices.get(k)?.p??null)??null;
    return [edge.displayId,e.sense,edge.sameSense,edge.curve.type,edge.curve,pts];
   }));
   target.push([f.id,f.displayId,body,axis,q,num,f.sameSense,loops]);
  }
  let g=groups.find(v=>v[0]===body&&Math.abs(v[1]-num.r)<=tol&&norm(cross(v[2],axis))<=axesTol);
  if(!g){g=[body,num.r,axis,[]];groups.push(g);}
  if(!g[3].some(x=>norm(sub(q,x))<=tol))g[3].push(q);
 }
 const candidates=[];
 for(const [body,r,axis,points] of groups){
  if(points.length<2)continue;
  const v=unit(sub(points[1],points[0]));
  if(!points.every(q=>norm(cross(sub(q,points[0]),v))<=tol))continue;
  const projections=points.map(q=>dot(q,v)).sort((a,b)=>a-b);
  const h=projections[1]-projections[0];
  if(projections.slice(1).every((q,j)=>Math.abs(q-projections[j]-h)<=tol))candidates.push([body,points.length,r,h]);
 }
 const rows=target.filter(x=>Math.abs(dot(x[3],target[0][3]))>1-axesTol);
 const P=[];
 for(const [f,id,b,a,q] of rows){
  let found=P.find(t=>norm(sub(t[0],q))<=tol);
  if(!found){found=[q,[]];P.push(found);}
  found[1].push([f,id,b]);
 }
 const tuples=P.map(q=>[q[0],q[1].sort((a,b)=>a[0]-b[0])]);
 const relevant=new Set(bodies.map(x=>x[0]));
 const attrs=[];
 for(const o of live.filter(n=>n.type===81&&relevant.has(n.values.owner))){
  const def=N.get(o.values.definition);
  const label=N.get(def?.values?.identifier)?.values?.string;
  const ints=o.values.fields.flatMap(j=>{
   const f=N.get(j);
   return f?.type===82?Array.from(f.values.values??[]):[];
  });
  if(['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','BODY_MATCH'].includes(label))attrs.push([o.values.owner,label,ints]);
 }
 const roles=attrs.filter(x=>x[1]==='ATOM_ID_2001'&&x[2].length===1&&x[2][0]===111).map(x=>x[0]);
 const selected=G.faces.filter(f=>roles.includes(f.body)).map(f=>[f.body,f.displayId,f.sameSense,f.surface.type,
      f.surface,f.loops.map(l=>l.coedges.map(e=>{
        const edge=G.edges.get(e.edge);
        return [edge.displayId,e.sense,edge.sameSense,edge.curve.type,edge.curve,edge.v?.map(k=>G.vertices.get(k)?.p??null)??null];
      }))]);
 return [kind,stage,bodies,groups.map(g=>[g[0],g[3].length]),candidates,tuples,target,attrs,selected];
}
for(const dir of ['test files original','test files new','test files online']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(root,dir,rel)),sha=createHash('sha256').update(raw).digest('hex');
  if(!sha.startsWith('c613782b'))continue;
  const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  if(map.sha!==sha)throw Error('unexpected fixture');
  const all=parts.streams(raw);
  for(const {name:s} of map.streams){
   const b=all[s];
   const m=s.match(/(?:Contents\/)?Config-(\d+)-Partition$/);
   if(!m)continue;
   const ts=parts.sections(b,0).out, runs=[];
   for(let j=0;j<ts.length;j++){
    if(ts[j].kind!=='partition')continue;
    const src=ts[j].body, X=xt.parse(src,true);
    if(X.error)throw Error('native partition');
    runs.push(evaluate(X,X.nodes,'final',null));
    const dt=ts[j+1];
    if(dt?.kind!=='deltas')continue;
    const replay=delta(Buffer.from(dt.body),{bytes:Buffer.from(src),parsed:X},xt,(stage,live)=>
      runs.push(evaluate(X,[...live.values()],stage.header[4]?'fork':'main',stage.id)));
    if(replay.error||Object.keys(replay.mismatch??{}).length)throw Error('native history replay');
   }
   out.push([+m[1],runs]);
  }
 }
}
console.log(JSON.stringify({rows:out.sort((a,b)=>a[0]-b[0])},null,2));
