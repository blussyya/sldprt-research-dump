'use strict';

// EXP-936. Match complete straight-edged planar footprints without using face IDs.
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(x=>p.resolve(x)),S=require(p.join(reader,'src/index.js'));
const G=require(p.join(reader,'src/geom/eval')),W=['0132519a','543861c9','a0ab30c8','09d353a9','2f121983'];
const T=1e-6;

function edges(f){
 const v=[];
 for(let i=0;i<f.vertices.length;i+=3)v.push(Array.from(f.vertices.slice(i,i+3)));
 const K=new Map(),C=new Map();
 for(const [i,p] of v.entries()){
  const key=p.map(x=>Math.round(x/1e-8)).join(':');if(!K.has(key))K.set(key,i);
  C.set(i,K.get(key));
 }
 const counts=new Map();
 for(let i=0;i<f.triangleIndices.length;i+=3){
  const t=[...f.triangleIndices.slice(i,i+3)].map(k=>C.get(k));
  if(new Set(t).size<3)continue;
  for(const [a,b]of[[t[0],t[1]],[t[1],t[2]],[t[2],t[0]]]){
   const k=a<b?a+':'+b:b+':'+a;
   if(!counts.has(k))counts.set(k,{a,b,n:0});
   counts.get(k).n++;
  }
 }
 return [...counts.values()].filter(z=>z.n===1).map(z=>[v[z.a],v[z.b]]);
}
function directed(A,B){
 let worst=0;
 for(const [p,q]of A){
  const v=G.sub(q,p),L=G.norm(v),d=G.mul(v,1/L),ranges=[];
  if(!(L>0))continue;
  for(const e of B){
   const x=e.map(v=>G.sub(v,p)),steps=x.map(v=>G.dot(v,d));
   const err=Math.max(...x.map((v,j)=>G.norm(G.sub(v,G.mul(d,steps[j])))));
   if(err>T)continue;
   const a=Math.max(0,Math.min(...steps)),b=Math.min(L,Math.max(...steps));
   if(b>a)ranges.push([a,b,err]);
  }
  ranges.sort((a,b)=>a[0]-b[0]);
  let end=0;
  for(const [a,b,e]of ranges){
   if(b<=end)continue;
   if(a>end+T)return Infinity;
   end=b;
   worst=Math.max(worst,e);
   if(end>=L-T)break;
  }
  if(end<L-T)return Infinity;
  worst=Math.max(worst,L-end,ranges[0]?.[0]??L);
 }
 return worst;
}
function boundaries(A,n){
 const out=[];
 for(const l of n.loops)for(const c of l.coedges){
  const e=A.edges.get(c.edge);
  if(e.curve.type!=='line'||!e.v?.every(Boolean))return null;
  out.push(e.v.map(v=>A.vertices.get(v).p));
 }
 return out.length?out:null;
}
function match(input,key){
 const d=S.parse(input).faces.filter(f=>f.metadata);
 const V=S.readBrep(input).parsed,M=S.brep.model(V),ids=new Set(V.nodes.filter(q=>q.type===14).flatMap(v=>[v.values.node_id,v.values.section_node_id]));
 const knownPolygons=M.faces.filter(v=>v.surface.type==='plane').map(v=>({n:v,b:boundaries(M,v)})).filter(x=>x.b);
 const areas=d.filter(f=>f.metadata.typeTag===4001);
 const out=[];
 for(const f of areas){
  const m=f.metadata,df=edges(f),cs=[];
  if(!df.length)continue;
  for(const o of knownPolygons){
   const Q=o.n.surface,P=[];
   for(let i=0;i<f.vertices.length;i+=3)P.push(Array.from(f.vertices.slice(i,i+3)));
   const planeError=Math.max(...P.map(v=>Math.abs(G.dot(G.sub(v,Q.p),Q.n))));
   if(planeError>T)continue;
   const dd=directed(df,o.b),nd=dd<=T?directed(o.b,df):Infinity;
   if(dd<=T&&nd<=T){
    const shift=G.mul(Q.n,10e-6),shifted=directed(df.map(a=>a.map(v=>G.add(v,shift))),o.b);
    if(shifted<=T)throw Error('normal-shift control accepted');
    cs.push({id:o.n.id,raw:o.n.displayId,dd,nd,planeError});
   }
  }
  out.push({raw:m.rawId,absent:!ids.has(m.rawId),candidates:cs,vertices:f.vertexCount,outline:df.length});
 }
 return {file:key,display:d.length,planar:areas.length,nativePlans:knownPolygons.length,
         results:out};
}
const out=[];
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const name of fs.readdirSync(path,{recursive:true})){
  if(!name.toLowerCase().endsWith('.sldprt'))continue;
  const b=fs.readFileSync(p.join(path,name)),h=createHash('sha256').update(b).digest('hex');
  if(!W.includes(h.slice(0,8))||out.some(q=>q.file===h))continue;
  out.push(match(b,h));
 }
}
const matches=out.flatMap(q=>q.results.filter(f=>f.absent&&f.candidates.length===1));
if(matches.length!==5||[...new Set(matches.map(f=>f.candidates[0].raw-f.raw))].sort((a,b)=>a-b).join(',')!=='-3,1,4')
 throw Error('unexpected set of renamed planar footprints');
console.log(JSON.stringify(out,null,2));
