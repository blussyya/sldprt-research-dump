'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [reader,root]=process.argv.slice(2).map(p=>path.resolve(p));
const want='5842e3da4c61efde420c43aca16b340488497428cd862f9c68454ef1f03e3df3';
const {delta}=require('../EXP659/delta_with_forks.cjs');
const X=require(reader+'/src/parasolid/xt');
const P=require(reader+'/src/parasolid/partition');
const G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native');
const D=require(reader+'/src/display');
const {edgePath}=require(reader+'/src/brep/volume');
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const {dist,add,mul,curvePoint,curveProject,TAU}=G;
const at=[...fs.readdirSync(root,{recursive:true})].filter(n=>/\.sldprt$/i.test(n)).map(n=>path.join(root,n)).find(p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex')===want);
assert(at);
const raw=fs.readFileSync(at), all=P.streams(raw,codec), source=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
const q=P.extractPrimary(raw,source,codec), parsed=P.assemble(source,q.name,codec,{}).parsed;
const d=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
assert.equal(d.faces.length,15);
const key=p=>p.map(x=>x||0).join(',');
function boundary(f){
 const edges=new Map(), points=new Map();
 for(let j=0;j<f.vertexCount;j++){
  const v=Array.from(f.vertices.slice(3*j,3*j+3));points.set(key(v),v);
 }
 for(let j=0;j<f.triangleIndices.length;j+=3){
  const ids=Array.from(f.triangleIndices.slice(j,j+3),i=>key(Array.from(f.vertices.slice(3*i,3*i+3))));
  if(new Set(ids).size!==3)continue;
  for(let k=0;k<3;k++){
   const pair=[ids[k],ids[(k+1)%3]].sort();const h=pair.join('/');
   if(!edges.has(h))edges.set(h,{pair,n:0}); edges.get(h).n++;
  }
 }
 const out=[...edges.values()].filter(q=>q.n===1).map(q=>q.pair);
 return {edges:out.length,points:[...new Set(out.flat())].map(s=>points.get(s))};
}
function distance(c,t0,t1,p){
 let pr=curveProject(c,p).t;
 const L=Math.min(t0,t1),R=Math.max(t0,t1);
 if(c.type==='circle'||c.type==='ellipse'){
  while(pr<L)pr+=TAU;while(pr>R&&pr-TAU>=L)pr-=TAU;
 }
 pr=Math.min(R,Math.max(L,pr));
 return dist(p,curvePoint(c,pr));
}

function inspect(f,m,b){
 let supported=true;
 const E=[],ends=[];
 for(const L of f.loops){
  for(const co of L.coedges){
   const e=m.edges.get(co.edge);
   if(!e?.curve){supported=false;continue;}
   const o=edgePath(e,m.vertices);
   if(!['line','circle','ellipse'].includes(o.c.type)){supported=false;continue;}
   E.push(o);
   if(e.v)for(const v of e.v)ends.push(m.vertices.get(v).p);
  }
 }
 if(!supported||!E.length||!b.points.length)return null;
 const toCurves=points=>Math.max(...points.map(p=>Math.min(...E.map(x=>distance(x.c,x.t0,x.t1,p)))));
 const residual=toCurves(b.points);
 const endpoints=ends.length?Math.max(...ends.map(p=>Math.min(...b.points.map(v=>dist(v,p))))):null;
 const shifted=f.surface.type==='plane'?toCurves(b.points.map(p=>add(p,mul(f.surface.x,1e-6)))):null;
 return {face:f.id,loops:f.loops.map(l=>l.coedges.length),boundaryVertices:b.points.length,
         boundaryToTrimMetres:residual,trimEndpointsToBoundaryMetres:endpoints,shiftedBoundaryMetres:shifted};
}
function facesInLinkOrder(parsed,m){
 if(m.bodies.length!==1)return null;
 const shells=m.bodies[0].regions.filter(r=>r.type==='solid').flatMap(r=>r.shells).filter(s=>s.faces.length);
 if(shells.length!==1)return null;
 const lookup=new Map(parsed.nodes.map(n=>[n.index,n]));
 const seen=new Set(),order=[];
 let at=lookup.get(shells[0].index)?.values.face;
 while(at&&!seen.has(at)){
  const f=lookup.get(at);
  if(f?.type!==14)return null;
  order.push(f.values.node_id);
  seen.add(at);
  at=f.values.next;
 }
 return !at&&order.length===m.faces.length?order:null;
}
const rawIds=d.faces.map(f=>f.metadata?.rawId??null);
const savedBoundaries=d.faces.map(boundary);
function evaluate(parsed,state){
 const m=build(parsed),chain=facesInLinkOrder(parsed,m);
 if(!chain)return {state,oneShell:false};
 const checked=savedBoundaries.map(b=>{
  return m.faces.map(f=>inspect(f,m,b)).filter(x=>x&&x.boundaryToTrimMetres<=20e-9&&
    (x.trimEndpointsToBoundaryMetres===null||x.trimEndpointsToBoundaryMetres<=20e-9));
 });
 const rawTagComparisons=[2,6].map(i=>{
  const same=m.faces.filter(f=>f.displayId===rawIds[i]);
  return same.length===1?inspect(same[0],m,savedBoundaries[i]):null;
 });
 return {state,oneShell:true,chain,unique:checked.filter(r=>r.length===1).length,rawTagComparisons,
         matches:checked.map(r=>r.map(x=>x.face)),uniqueGeometry:checked.map(r=>r.length===1?r[0]:null)};
}
const checks=[evaluate(parsed,'selected')];
const sections=P.sections(source[q.name],0,codec).out;
for(const [j,section]of sections.entries()){
 if(section.kind!=='partition')continue;
 const bytes=Buffer.from(section.body),head=X.parse(bytes,true);
 checks.push(evaluate(head,[j,'head']));
 const next=sections[j+1];
 if(next?.kind==='deltas')delta(Buffer.from(next.body),{bytes,parsed:head},X,(g,live)=>{
  checks.push(evaluate({...head,nodes:[...live.values()]},[j,g.id]));
 });
}
console.log(JSON.stringify({file:want,rawIds,checks},null,1));
