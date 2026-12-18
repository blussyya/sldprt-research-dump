'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [reader,args,...roots]=process.argv.slice(2).map(a=>p.resolve(a));
const P=require(reader+'/src/parasolid/partition'),{build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const name=Buffer.from('moTransRefPlaneData_c','ascii'),prefix=Buffer.from([255,255,1,0,name.length,0]);
const marker=Buffer.concat([prefix,name]);
const A=JSON.parse(execFileSync('xz',['-dc',args])).rows,Q=new Map(A.filter(r=>r.bodies.length===1).map(r=>[r.file,r]));
const out=[],stats={};
const inc=k=>stats[k]=(stats[k]??0)+1;
const fits=(d,a,z)=>Object.fromEntries(['old','new','half'].map((k,j)=>[k,Array.from({length:105},(_,i)=>i+1).filter(q=>{
 const c=j===0?.025*d/q:(j===1?.05:.025)*d/(6+1.6*q);
 return a<=c&&c<z;
})]));
function box(b){
 const C=[];
 for(let i=b.indexOf(marker);i>=0;i=b.indexOf(marker,i+1)){
  const q=i+marker.length;
  if(q+105>b.length)continue;
  const v=Array.from({length:10},(_,j)=>b.readDoubleLE(q+25+j*8));
  if(v.some(x=>!Number.isFinite(x)))continue;
  const m=v.slice(0,3),hi=v.slice(3,6),lo=v.slice(6,9);
  if(hi.some((x,j)=>x<lo[j]))continue;
  const D=G.dist(hi,lo);
  const e=G.dist(m,hi.map((x,j)=>(x+lo[j])/2)),r=Math.abs(D*.5-v[9]);
  if(D>0&&Math.max(e,r)<=1e-12)C.push({at:q+97,diagonal:2*v[9]});
 }
 return C;
}
for(const root of roots)for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,n)),h=createHash('sha256').update(raw).digest('hex');
 if(!Q.has(h))continue;
 const q=Q.get(h),[body]=q.bodies;
 Q.delete(h);
 const A=P.streams(raw,codec),native=Object.fromEntries(Object.entries(A).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const ref=P.extractPrimary(raw,native,codec),key=ref.name.match(/Config-\d+/)?.[0];
 const M=build(P.assemble(native,ref.name,codec,{}).parsed);
 if(new Set(M.faces.map(f=>f.body)).size!==1){inc('multibody');continue;}
 if(!key){inc('noConfig');continue;}
 const cfg=Object.entries(A).filter(([k])=>k.split('/').at(-1)===key);
 if(cfg.length!==1){inc('noConfigStream');continue;}
 const [k,v]=cfg[0],C=box(Buffer.from(v));
 if(C.length!==1){inc('noSingleConsistentSavedBox');continue;}
 const est=body.box.diagonal,saved=C[0].diagonal,err=Math.abs(est-saved);
 const old=fits(est,body.lo,body.hi),writer=fits(saved,body.lo,body.hi);
 if(err>1e-9)inc('diagonalDifferentByMoreThanOneNm');
 for(const n of ['old','new','half']){
  if(writer[n].length&&!old[n].length)inc(n+'NewFit');
  if(!writer[n].length&&old[n].length)inc(n+'LostFit');
  if(writer[n].join(',')!==old[n].join(','))inc(n+'ChangedCandidates');
  if(writer[n].length)inc(n+'FitSaved');
  if(old[n].length)inc(n+'FitDerived');
 }
 out.push({file:h,code:q.code,stream:k,field:C[0].at,savedDiagonalMetres:saved,nativeDiagonalMetres:est,
  differenceMetres:err,body:body.body,radii:body.radii,lo:body.lo,hi:body.hi,nativeBoxFits:old,savedBoxFits:writer});
}
if(Q.size)throw Error('Some fixtures were not found');
console.log(JSON.stringify({stats,rows:out.sort((a,b)=>a.file.localeCompare(b.file))},null,1));
