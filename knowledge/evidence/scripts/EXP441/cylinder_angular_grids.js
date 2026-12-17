'use strict';

// EXP-441. Check the uniform circular samples of complete cylinders.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const [root,maps,reader,out]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const digest=x=>crypto.createHash('sha256').update(x).digest('hex');
const rd=x=>JSON.parse(zlib.gunzipSync(fs.readFileSync(x)));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((z,x,i)=>z+x*b[i],0);
const tau=2*Math.PI,tol=1e-5,seen=new Set(),rows=[],totals={};
function check(b,legacy,model,d,i,j,c){
 for(const f of extractDisplayLists(b,legacy).faces){
  const ids=new Set(f.edgeAnnotations.filter(a=>a.id).map(a=>a.id));
  if(ids.size!==2)continue;
  const choices=model.faces.filter(face=>{
   if(face.surface.type!=='cylinder')return false;
   const es=face.loops.flatMap(l=>l.coedges.map(c=>model.edges.get(c.edge)));
   return es.every(e=>e.curve.type==='circle')&&new Set(es.map(e=>e.displayId)).size===ids.size&&
          es.every(e=>ids.has(e.displayId));
  });
  if(choices.length!==1)continue;
  const [face]=choices,S=face.surface,Y=cross(S.a,S.x),angles=[];
  let maxDeviation=0;
  for(let i=0;i<f.vertexCount;i++){
   const Q=Array.from(f.vertices.slice(3*i,3*i+3),(x,k)=>x-S.p[k]);
   const x=dot(Q,S.x),y=dot(Q,Y);
   maxDeviation=Math.max(maxDeviation,Math.abs(Math.hypot(x,y)-S.r));
   const theta=Math.atan2(y,x);angles.push(theta<0?theta+tau:theta);
  }
  angles.sort((a,b)=>a-b);
  const unique=[];
  for(const t of angles)if(!unique.length||t-unique.at(-1)>tol)unique.push(t);
  if(unique.length>1&&tau+unique[0]-unique.at(-1)<=tol)unique.pop();
  const n=unique.length,spacing=tau/n;
  const stepError=n?Math.max(...unique.map((v,k)=>Math.abs((k+1<n?unique[k+1]-v:tau+unique[0]-v)-spacing))):null;
  const accepted=n>=7&&maxDeviation<=1e-6&&stepError<=tol;
  totals.checked=(totals.checked??0)+1;
  totals.uniform=(totals.uniform??0)+Number(accepted);
  if(accepted){
   const low=S.r*(1-Math.cos(Math.PI/n));
   const high=n>24?S.r*(1-Math.cos(Math.PI/(n-1))):null;
   rows.push([d,i,j,c,face.displayId,S.r,n,maxDeviation,stepError,low,high]);
  }
 }
}
for(const folder of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(path.join(root,folder),{recursive:true}).sort()){
  if(!/.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,folder,rel)),d=digest(raw);
  if(seen.has(d))continue;seen.add(d);
  const m=rd(path.join(maps,d+'.json.gz')),all=P.streams(raw),model=build(P.readBody(raw).parsed);
  for(const s of m.streams){
   if(s.type==='DisplayLists')check(Buffer.from(all[s.name]),m.container==='ole',model,d,s.id,null,m.version);
   if(s.type==='DisplayLists__ZLB'){
    for(const [j,p] of s.parts.entries()){
     const b=Buffer.concat(p.chunks.map(([a,z])=>zlib.inflateSync(all[s.name].subarray(a+8,z))));
     check(b,true,model,d,s.id,j,m.version);
    }
   }
  }
 }
}
const bySlice={};
for(const [d,i,j,c,id,r,n,e1,e2,lo,hi] of rows){
 const list=bySlice[d]??(bySlice[d]={byN:{},maxLowerBound:0,minUpperBound:null});
 list.byN[n]=(list.byN[n]??0)+1;
 list.maxLowerBound=Math.max(list.maxLowerBound,lo);
 if(hi!==null)list.minUpperBound=Math.min(list.minUpperBound??Infinity,hi);
}
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||(a[2]??-1)-(b[2]??-1)||a[4]-b[4]);
const raw=Buffer.from(JSON.stringify(rows));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({totals,bySlice,rangesSHA256:digest(raw)},null,2));
