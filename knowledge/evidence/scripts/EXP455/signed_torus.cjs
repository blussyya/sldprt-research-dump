'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const src=path.join(path.resolve(process.argv[2]),'src');
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native')),G=require(path.join(src,'geom/eval'));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const d=(a,b)=>Math.hypot(...a.map((q,k)=>q-b[k]));
const TAU=2*Math.PI;
function inverseBranches(s,p){
 const v=G.sub(p,s.c),x=G.dot(v,s.x),y=G.dot(v,G.cross(s.a,s.x)),h=G.dot(v,s.a),rho=Math.hypot(x,y),u=Math.atan2(y,x);
 const draft=[{u,v:Math.atan2(h,rho-s.R)},{u:u+Math.PI,v:Math.atan2(h,-rho-s.R)}];
 return draft.map((q,k)=>[d(G.surfaceEval(s,q.u,q.v).p,p),k,q]).sort((a,b)=>a[0]-b[0]);
}
function test(s){
 const counts=[0,0].map(()=>({samples:0,oldPass:0,newPass:0,maxOld:0,maxNew:0,newWrongBranch:0,uvError:0}));
 for(let i=0;i<37;i++)for(let j=0;j<43;j++){
  const u=TAU*(i+.375)/37,v=TAU*(j+.325)/43;
  const p=G.surfaceEval(s,u,v).p,rho=s.R+s.r*Math.cos(v);
  if(Math.abs(rho)<1e-9)continue;
  const base=G.surfaceInverse(s,p),best=inverseBranches(s,p)[0];
  const rec=G.surfaceEval(s,base.u,base.v).p,old=d(p,rec);
  const b=rho<0?1:0,c=counts[b];
  function periodic(a,b){const x=a-b;return Math.abs(x-TAU*Math.round(x/TAU));}
  c.samples++;c.oldPass+=old<=1e-9;c.newPass+=best[0]<=1e-9;c.newWrongBranch+=b!==best[1];
  c.maxOld=Math.max(c.maxOld,old);c.maxNew=Math.max(c.maxNew,best[0]);
  c.uvError=Math.max(c.uvError,periodic(best[2].u,u),periodic(best[2].v,v));
 }
 return counts;
}
const files=[];
for(const x of process.argv.slice(3)){
 const p=path.resolve(x);
 if(fs.statSync(p).isDirectory())files.push(...fs.readdirSync(p).filter(f=>/\.sldprt$/i.test(f)).map(f=>path.join(p,f)));
 else files.push(p);
}
const seen=new Set(),global={files:0,parsed:0,faces:0,allTori:0,nonRingTori:0,negativeMajor:0,negativeMinor:0},rows=[];
for(const f of files.sort()){
 const raw=fs.readFileSync(f),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(seen.has(sha))continue;seen.add(sha);global.files++;
 let m,sche;
 try{
  const all=P.streams(raw,codec);
  const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const p=P.extractPrimary(raw,native,codec),q=P.assemble(native,p.name,codec,{}).parsed;
  if(q.error)continue;
  m=N.build(q);sche=q.header.schema;
 }catch(e){continue;}
 global.parsed++;global.faces+=m.faces.length;
 for(const face of m.faces){
  const s=face.surface;
  if(s.type!=='torus')continue;
  global.allTori++;
  global.negativeMajor+=s.R<0;global.negativeMinor+=s.r<0;
  if(s.R<s.r){global.nonRingTori++;rows.push({sha,sche,face:face.displayId,ratios:s.R/s.r,signs:s.R<0?'negative-major':'positive-major',check:test(s)});}
  else if(face===m.faces[0]&&m.faces.length===1)rows.push({sha,sche,face:face.displayId,ratios:s.R/s.r,signs:'ring control',check:test(s)});
 }
}
console.log(JSON.stringify({global,rows}));
