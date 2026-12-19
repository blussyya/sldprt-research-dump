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
function twoSum(a,b){
 const sum=a+b,hold=sum-a;
 return [sum,(a-(sum-hold))+(b-hold)];
}
function twoProd(a,b){
 const p=a*b,k=134217729,t=k*a,u=k*b;
 const ah=t-(t-a),bh=u-(u-b),al=a-ah,bl=b-bh;
 return [p,((ah*bh-p)+ah*bl+al*bh)+al*bl];
}
function fused(a,b,c){
 const [p,e]=twoProd(a,b),[s,f]=twoSum(p,c);
 return s+(e+f);
}
function doNormals(f,hit,V){
 if(f.normals?.length!==V.length*3)return null;
 const {s,n,Y,U}=hit,offset=hit.f.sameSense?1:-1;
 const fields=['angular','unitAngular','unitRaw','wrongSide','signedZero','positionDirection'];
 const out={read:V.length,exact:Object.fromEntries(fields.map(k=>[k,0])),near:Object.fromEntries(fields.map(k=>[k,0]))};
 const rawA=hit.rawAxis??s.a,rawX=hit.rawX??s.x,rawY=G.cross(rawA,rawX);
 for(let i=0;i<V.length;i++){
  const [r,k]=V[i],phi=k<0?U[r].phase:k*tau/n,c=Math.cos(phi),t=Math.sin(phi);
  const P=G.add(G.mul(s.x,c),G.mul(Y,t)),C=G.add(G.mul(rawX,c),G.mul(rawY,t)),Q=G.sub(Array.from(f.vertices.slice(i*3,i*3+3)),s.p);
  const Dir=G.unit(G.sub(Q,G.mul(s.a,G.dot(s.a,Q))));
  const F=[P,G.unit(P),G.unit(C),G.mul(P,-1),P.map(x=>Math.abs(x)<1e-12?0:x),Dir].map(q=>G.mul(q,offset));
  const truth=Array.from(f.normals.slice(i*3,i*3+3));
  for(let j=0;j<F.length;j++){
   out.near[fields[j]]+=G.dist(truth,F[j])<=1e-5;
   out.exact[fields[j]]+=F[j].every((x,i)=>Object.is(Math.fround(x),truth[i]));
  }
 }
 return out;
}
function exactPositions(f,hit,V){
 const {s,n,Y,U}=hit;
 const forms=['circleAngleProduct','circleAngleQuotient','circleAngleFraction','circleSignedAngle','cylinderBase',
              'circleTrimBasis','circleRadiusLast','rawAxes','rawOrthoY','rawTrimCenter','rawProjection','snapPositiveZero','snapSignedZero','cardinalSnap','recurrence','fusedXFirst','fusedYFirst','fusedRaw','compensatedSum'];
 const data=Object.fromEntries(forms.map(n=>[n,0]));
 const rawA=hit.rawAxis??s.a, rawX=hit.rawX??s.x,rawY=G.cross(rawA,rawX);
 const seed=Array.from({length:n},(_,i)=>i===0?[1,0]:null), cs=Math.cos(tau/n),sn=Math.sin(tau/n);
 for(let k=1;k<n;k++){const [x,y]=seed[k-1];seed[k]=[x*cs-y*sn,x*sn+y*cs];}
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
  const drawCS=(o,x,y,a,b)=>o.map((v,j)=>v+(a*s.r*x[j]+b*s.r*y[j]));
  const rco=Math.cos(product),rsn=Math.sin(product),o=G.add(s.p,G.mul(rawA,ring.level));
  const proj=G.dot(G.sub(c.c,s.p),rawA),q0=G.add(s.p,G.mul(rawA,proj));
  const cardinal=k>=0&&((4*k)%n===0)?[[1,0],[0,1],[-1,0],[0,-1]][4*k/n]:[rco,rsn];
  render.push(drawCS(o,rawX,rawY,rco,rsn),drawCS(o,rawX,G.unit(rawY),rco,rsn),drawCS(c.c,rawX,rawY,rco,rsn),
     drawCS(q0,rawX,rawY,rco,rsn),render[4].map(x=>Math.abs(x)<1e-12?0:x),
     render[4].map(x=>Math.abs(x)<1e-12?Math.sign(x)*0:x),drawCS(G.add(s.p,G.mul(s.a,ring.level)),s.x,Y,...cardinal),
     drawCS(G.add(s.p,G.mul(s.a,ring.level)),s.x,Y,...(k<0?[rco,rsn]:seed[k])));
  const center=G.add(s.p,G.mul(s.a,ring.level)),pc=s.r*rco,ps=s.r*rsn;
  render.push(center.map((a,j)=>fused(s.x[j],pc,fused(Y[j],ps,a))),
              center.map((a,j)=>fused(Y[j],ps,fused(s.x[j],pc,a))),
              q0.map((a,j)=>fused(rawX[j],pc,fused(rawY[j],ps,a))),
              center.map((a,j)=>{
                 const [x,e]=twoProd(s.x[j],pc),[y,g]=twoProd(Y[j],ps);
                 const [u,i0]=twoSum(a,x),[v,w]=twoSum(u,y);
                 return v+(e+g+i0+w);
              }));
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
 const sel=P.extractPrimary(raw,native,codec),parsed=P.assemble(native,sel.name,codec,{}).parsed,m=build(parsed);
 const rawAxes=new Map();
 for(const q of parsed.nodes)if(q.values.axis&&q.values.x_axis&&q.values.radius!==undefined){
  if(!rawAxes.has(q.values.node_id))rawAxes.set(q.values.node_id,[]);
  rawAxes.get(q.values.node_id).push(q.values);
 }
 const Q=m.faces.filter(f=>W.has(f.id)).map(f=>{
  const q=W.get(f.id);
  if(f.surface.type!=='cylinder'||f.surface.r!==q.r||f.loops.length!==2)throw Error('native cylinder witness');
  const forms=rawAxes.get(f.surface.node)??[];
  const R0=forms.find(w=>w.radius===f.surface.r&&w.pvec?.every((x,j)=>x===f.surface.p[j]));
  return {f,n:q.checks[0].n,s:f.surface,rawAxis:R0?.axis,rawX:R0?.x_axis,check:q.checks,code:q.code,group:q.group,...rings(f,m)};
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
             loops:q.U.map(u=>[u.k,u.finSense,u.edgeSense,u.edgeNormal,u.phase]),extras:q.check.map(x=>x.observedAdded),rawFrame:!!q.rawAxis,
             strips:summarize(t,q,V),bitPositions:exactPositions(t,q,V),vertexCount:t.vertexCount,normalBits:doNormals(t,q,V)});
 }
 bump('unmatchedFaces',W.size-local.size);
}
if(seen.size!==wanted.size)throw Error('missing files');
console.log(JSON.stringify({issues,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)},null,1));
