'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [reader,reports,...roots]=process.argv.slice(2).map(a=>p.resolve(a));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),D=require(p.join(reader,'src/display')),
 G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native')),
 J=require(p.join(reader,'src/brep/display-join'));
const W=new Map(),T=2e-8,E=1e-4,tau=2*Math.PI,rows=[];
const gap=(a,b)=>Math.abs(Math.atan2(Math.sin(a-b),Math.cos(a-b)));
for(const n of fs.readdirSync(reports).sort().filter(x=>/\.json(?:\.xz)?$/.test(x))){
 const q=p.join(reports,n),text=n.endsWith('.xz')?execFileSync('xz',['-dc',q],{maxBuffer:32*1024*1024}):fs.readFileSync(q);
 for(const Q of JSON.parse(text).rows)for(const [i,v]of Q.checks.entries()){
  if(!v||v.same)continue;
  if(!W.has(Q.file))W.set(Q.file,[]);
  W.get(Q.file).push([Q,i,v]);
 }
}
function boundary(f,c,s,label){
 const candidates=[],vertices=[],sy=G.cross(s.a,s.x);
 const groups=new Map();
 for(const b of f.edgeAnnotations??[])for(const k of b.vertices){
  const x=Array.from(f.vertices.slice(k*3,k*3+3)),v=G.sub(x,c.c);
  if(Math.abs(G.dot(v,s.a))>T||Math.abs(G.norm(v)-c.r)>T)continue;
  const a=Math.atan2(G.dot(v,sy),G.dot(v,s.x));
  if(!groups.has(b.id))groups.set(b.id,[]);
  if(!groups.get(b.id).some(q=>gap(a,q)<=E/4))groups.get(b.id).push(a);
  if(!candidates.some(q=>gap(a,q)<=E/4)){candidates.push(a);vertices.push([a,x]);}
 }
 return {points:candidates,withNativeLabel:groups.get(label)??[],vertices};
}
for(const root of roots)for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,n)),sha=createHash('sha256').update(raw).digest('hex'),target=W.get(sha);
 if(!target)continue;
 W.delete(sha);
 const all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const which=P.extractPrimary(raw,native,codec),cur=P.assemble(native,which.name,codec,{}),M=build(cur.parsed);
 const D0=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),join=J.join(D0.faces,M);
 for(const [Q,i,R]of target){
  const f=M.faces.find(f=>f.id===Q.face),s=f.surface;
  const rings=f.loops.flatMap(l=>l.coedges.map(a=>{
   const e=M.edges.get(a.edge),c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
   return {e,c,t:G.dot(G.sub(c.c,s.p),s.a)};
  })).sort((a,b)=>a.t-b.t);
  const {e,c}=rings[i],base=Array.from({length:R.n},(_,i)=>tau*i/R.n);
  const shared=M.faces.filter(g=>g.id!==f.id&&g.loops.some(l=>l.coedges.some(a=>a.edge===e.id)));
  function geometry(F,w,both=false){
   let levels=0;
   for(let at=0;at<F.vertices.length;at+=3){
    const x=Array.from(F.vertices.slice(at,at+3)),e=J.residual(w,x);
    if(e===null||!Number.isFinite(e)||Math.abs(e)>T)return false;
    if(both){
     const t=G.dot(G.sub(x,s.p),s.a);
     if(Math.abs(t-rings[0].t)<=T)levels|=1;
     else if(Math.abs(t-rings[1].t)<=T)levels|=2;
     else return false;
    }
   }
   return both?levels===3:true;
  }
  let how='named',observed=join.flatMap((j,i)=>j.face?.id===f.id?[boundary(D0.faces[i],c,s,e.displayId)]:[]);
  if(observed.length!==1){
   how='geometry';
   observed=D0.faces.filter(df=>geometry(df,s,true)).map(df=>boundary(df,c,s,e.displayId));
  }
  if(observed.length!==1){
   rows.push({file:sha,face:f.id,ring:i,edge:e.id,missingJoin:observed.length});continue;
  }
  const [own]=observed,extra=own.points.filter(v=>base.every(a=>gap(a,v)>E));
  const comparisons=[];
  for(const g of shared){
      let how='named',set=join.flatMap((j,i)=>j.face?.id===g.id?[boundary(D0.faces[i],c,s,e.displayId)]:[]);
   if(!set.length){
    how='geometry';
    set=D0.faces.filter(df=>geometry(df,g.surface)).map(df=>boundary(df,c,s,e.displayId))
      .filter(q=>q.withNativeLabel.length>=9);
   }
   comparisons.push({face:g.id,kind:g.surface.type,how,sets:set.map(q=>({
    ring:q.points.length,sameEdgeId:q.withNativeLabel.length,sharedExtras:extra.filter(a=>q.points.some(b=>gap(a,b)<=E)).length,
    sameEdgeExtras:extra.filter(a=>q.withNativeLabel.some(b=>gap(a,b)<=E)).length,
    bitExactExtras:own.vertices.filter(([u])=>extra.some(a=>gap(a,u)<=E)).filter(([,x])=>
      q.vertices.some(([,y])=>x.every((v,i)=>Object.is(v,y[i])))).length,
    maxExtraPositionErrorMetres:Math.max(0,...own.vertices.filter(([u])=>extra.some(a=>gap(a,u)<=E))
      .map(([,x])=>Math.min(...q.vertices.map(([,y])=>G.dist(x,y)))))
   }))});
  }
  const half=extra.filter(a=>base.some(b=>gap(a,b+Math.PI/R.n)<=E));
  const missingMidpoints=base.map((x,i)=>[x+Math.PI/R.n,i]).filter(([x])=>half.every(v=>gap(v,x)>E)).map(([,i])=>i);
  rows.push({file:sha,code:Q.code,face:f.id,ring:i,edge:e.id,displayEdge:e.displayId,
             measured:R.observedAdded,ownPoints:own.points.length,ownExtras:extra.length,
             ownLabel:own.withNativeLabel.length,exactHalfSteps:half.length,missingBaseIntervals:missingMidpoints,how,comparisons});
 }
}
if(W.size)throw Error('missing targets');
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face),null,2));
