'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const [reader,reports,...roots]=process.argv.slice(2).map(s=>p.resolve(s));
const P=require(reader+'/src/parasolid/partition'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},wanted=new Map(),seen=new Set(),rows=[],issues={};
const tau=2*Math.PI,T=2e-8,angleTol=1e-4;
const mod=(x,n)=>((x%n)+n)%n,bump=(k,n=1)=>issues[k]=(issues[k]??0)+n;
for(const name of ['original','net']){
 const raw=execFileSync('xz',['-dc',p.join(reports,'checked-'+name+'.json.xz')],{maxBuffer:32*1024*1024});
 for(const r of JSON.parse(raw).rows){
  if(!r.checks.every(v=>v?.same)||r.checks.some(v=>v.observedAdded>1)||r.checks[0].n!==r.checks[1].n)continue;
  if(!wanted.has(r.file))wanted.set(r.file,new Map());
  wanted.get(r.file).set(r.face,{...r,group:name});
 }
}
function rings(f,m){
 const s=f.surface,Y=G.cross(s.a,s.x);
 const U=f.loops.map((l,k)=>{
  const fin=l.coedges[0],e=m.edges.get(fin.edge),c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  const level=G.dot(G.sub(c.c,s.p),s.a),phase=mod(Math.atan2(G.dot(c.x,Y),G.dot(c.x,s.x)),tau);
  return {k,level,phase,curve:c,finSense:fin.sense,edgeSense:e.sameSense,edgeNormal:Math.round(G.dot(c.n,s.a))};
 }).sort((a,b)=>a.level-b.level);
 return {Y,U};
}
function nearest(hit,q){
 const {s,n,Y,U,check}=hit,v=G.sub(q,s.p),h=G.dot(v,s.a),u=G.dot(v,s.x),w=G.dot(v,Y);
 if(Math.abs(Math.hypot(u,w)-s.r)>T)return null;
 const r=Math.abs(h-U[0].level)<=T?0:Math.abs(h-U[1].level)<=T?1:-1;
 if(r<0)return null;
 const a=mod(Math.atan2(w,u),tau), i=Math.round(a*n/tau), delta=Math.abs(a-(i*tau/n));
 if(delta<=angleTol)return [r,mod(i,n)];
 const g=Math.abs(Math.atan2(Math.sin(a-U[r].phase),Math.cos(a-U[r].phase)));
 if(g<=angleTol&&check[r].observedAdded===1)return [r,-1];
 return null;
}
function exactPositions(f,hit,V){
 const {s,n,Y,U}=hit;
 const forms=['circleAngleProduct','circleAngleQuotient','circleAngleFraction','circleSignedAngle','cylinderBase',
              'circleTrimBasis','circleRadiusLast'];
 const data=Object.fromEntries(forms.map(n=>[n,0]));
 const D={zeroSignOnly:0,nearZeroOnly:0,maxFloatError:0,outsideHalfNanometre:0,selectedNearZero:0};
 for(const [[r,k],i]of V.map((x,i)=>[x,i])){
  const ring=U[r],c=ring.curve,product=k<0?ring.phase:k*(tau/n);
  const base=[0,3,6].map(j=>f.vertices[i*3+j/3]);
  const values=[product,k<0?product:k*tau/n,k<0?product:k/n*tau,
                product>Math.PI?product-tau:product];
  const draw=(o,th,radiusLast=false)=>o.map((x,j)=>radiusLast?
    x+s.r*(s.x[j]*Math.cos(th)+Y[j]*Math.sin(th)):
    x+(s.x[j]*(s.r*Math.cos(th))+Y[j]*(s.r*Math.sin(th))));
  const render=[...values.map(th=>draw(c.c,th)),draw(G.add(s.p,G.mul(s.a,ring.level)),product),
                G.curvePoint(c,ring.edgeNormal*(product-ring.phase)),draw(c.c,product,true)];
  for(const [j,q]of render.entries())data[forms[j]]+=q.every((x,i)=>Object.is(Math.fround(x),base[i]));
  const q=render[4].map(Math.fround),idx=q.flatMap((x,i)=>Object.is(x,base[i])?[]:[i]);
  if(idx.length){
   D.zeroSignOnly+=idx.every(i=>q[i]===0&&base[i]===0);
   D.nearZeroOnly+=idx.every(i=>Math.abs(q[i])<1e-12&&Math.abs(base[i])<1e-12);
   D.selectedNearZero+=idx.some(i=>Math.abs(q[i])<1e-12&&Math.abs(base[i])<1e-12);
   const max=Math.max(...idx.map(i=>Math.abs(q[i]-base[i])));
   D.outsideHalfNanometre+=max>0.5e-9;
   D.maxFloatError=Math.max(max,D.maxFloatError);
  }
 }
 return {...data,diagnostic:D};
}
function summarize(f,hit,V){
 const {n}=hit,st=[];
 for(let j=0,i=0;j<f.stripLengths.length;j++){
  const count=f.stripLengths[j],S=V.slice(i,i+count);i+=count;
  const start=S.slice(0,Math.min(5,S.length));
  const clean=S.every(x=>x[1]>=0);
  let model=[];
  if(clean){
   for(const sign of [1,-1])for(const u of [0,1])for(const relative of [0,1,-1]){
    const first=S[0][1];
    const cols=S.every(([r,k],j)=>r===(j+u)%2&&k===mod(first+Math.floor(j/2)*sign+(j%2?relative:0),n));
    if(cols)model.push([u,sign,relative]);
   }
  }
  st.push({count,start,clean,model,end:S.slice(-2),seamRepeated:S[0][0]===S.at(-2)?.[0]&&S[0][1]===S.at(-2)?.[1]});
 }
 return st;
}
for(const root of roots)for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),key=createHash('sha256').update(raw).digest('hex');
 if(seen.has(key)||!wanted.has(key))continue;seen.add(key);
 const W=wanted.get(key),all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const sel=P.extractPrimary(raw,native,codec),m=build(P.assemble(native,sel.name,codec,{}).parsed);
 const Q=m.faces.filter(f=>W.has(f.id)).map(f=>{
  const q=W.get(f.id);
  if(f.surface.type!=='cylinder'||f.surface.r!==q.r||f.loops.length!==2)throw Error('native cylinder witness');
  return {f,n:q.checks[0].n,s:f.surface,check:q.checks,code:q.code,group:q.group,...rings(f,m)};
 });
 const d=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),local=new Set();
 for(const t of d.faces){
  if(t.vertexCount<18)continue;
  const at=i=>Array.from(t.vertices.slice(i*3,i*3+3));
  const pre=[at(0),at(1),at(2)],cands=[];
  for(const q of Q){
   if(pre.some(v=>nearest(q,v)===null))continue;
   const V=[];
   for(let i=0;i<t.vertexCount;i++){const k=nearest(q,at(i));if(!k)break;V.push(k);}
   if(V.length!==t.vertexCount)continue;
   const counts=[0,1].map(r=>new Set(V.filter(a=>a[0]===r).map(a=>a[1])).size);
   if(counts.some((n,i)=>n!==q.check[i].stored))continue;
   cands.push([q,V]);
  }
  if(cands.length!==1){if(cands.length>1)bump('ambiguous');continue;}
  const [q,V]=cands[0];
  if(local.has(q.f.id)){bump('duplicate');continue;}
  local.add(q.f.id);
  rows.push({file:key,face:q.f.id,code:q.code,group:q.group,n:q.n,sameSense:q.f.sameSense,
             loops:q.U.map(u=>[u.k,u.finSense,u.edgeSense,u.edgeNormal,u.phase]),extras:q.check.map(x=>x.observedAdded),
             strips:summarize(t,q,V),bitPositions:exactPositions(t,q,V),vertexCount:t.vertexCount});
 }
 bump('unmatchedFaces',W.size-local.size);
}
if(seen.size!==wanted.size)throw Error('missing files');
console.log(JSON.stringify({issues,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)},null,1));
