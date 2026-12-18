'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,census,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),D=require(p.join(reader,'src/display')),G=require(p.join(reader,'src/geom/eval')),
 {build}=require(p.join(reader,'src/brep/native')),J=require(p.join(reader,'src/brep/display-join'));
const {cross,sub,dot,norm}=G,tau=2*Math.PI,T=2e-8,A=1e-4;
const allRows=JSON.parse(require('node:child_process').execFileSync('xz',['-dc',census],{maxBuffer:12*1024*1024})).rows;
const by=new Map(),counts={},rows=[];
const inc=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const r of allRows){if(!by.has(r.file))by.set(r.file,[]);by.get(r.file).push(r);}
const hash=b=>createHash('sha256').update(b).digest('hex');
const mod=x=>((x%tau)+tau)%tau;
const angular=(a,b)=>Math.abs(Math.atan2(Math.sin(a-b),Math.cos(a-b)));
const nearest=(t,Q)=>Math.min(...Q.map(a=>angular(t,a)));
const grid=(n,q)=>Array.from({length:n},(_,i)=>mod(q+i*tau/n));
function points(F,S,C){
 const Y=cross(C.a,C.x),Q=[];
 for(let i=0;i<F.vertices.length;i+=3){
  const x=Array.from(F.vertices.slice(i,i+3)),v=sub(x,C.p),d=J.residual(S,x);
  if(!Number.isFinite(d)||Math.abs(d)>T)return null;
  Q.push({t:dot(v,C.a),r:norm(cross(v,C.a)),a:mod(Math.atan2(dot(v,Y),dot(v,C.x)))});
 }
 return Q;
}
function unique(P){
 const R=[];
 for(const v of P)if(!R.some(a=>angular(a,v.a)<=A/4))R.push(v.a);
 return R;
}
const test=(P,Q)=>({predicted:Q.length,observed:P.length,
 observedMatched:P.filter(t=>nearest(t,Q)<=A).length,predictedMatched:Q.filter(t=>nearest(t,P)<=A).length});
function equal(T){return T.predicted===T.observed&&T.observedMatched===T.observed&&T.predictedMatched===T.predicted;}
function base(e){return e.curve.type==='trimmed'?e.curve.basis:e.curve;}
function stationSet(ps,r){return unique(ps.filter(v=>Math.abs(v.r-r.r)<=T&&Math.abs(v.t-r.t)<=T));}
function check(C,M,Df,Q){
 const s=C.surface,y=cross(s.a,s.x),phase=x=>mod(Math.atan2(dot(x,y),dot(x,s.x)));
 const R=C.loops.flatMap(l=>l.coedges).map(v=>{
  const e=M.edges.get(v.edge),c=base(e);
  return {id:e.id,tag:e.displayId,t:dot(sub(c.c,s.p),s.a),r:c.r,phase:phase(c.x)};
 }).sort((a,b)=>a.t-b.t);
 for(const [k,r]of R.entries()){
  const T0=M.faces.filter(f=>f.surface.type==='torus'&&f.loops.some(l=>l.coedges.some(q=>q.edge===r.id)));
  if(!T0.length)continue;
  inc('sharedNativeTorusEdges');
  const ctrl=Q.checks[1-k];
  if(!ctrl||!ctrl.same){inc('noOppositeCylinderBase');continue;}
  const C0=Df.flatMap(f=>{
   const P=points(f,s,s);
   if(!P)return [];
   const rings=R.map(z=>stationSet(P,z));
   if(rings.some(a=>a.length<9)||P.some(v=>!R.some(z=>Math.abs(v.t-z.t)<=T&&Math.abs(v.r-z.r)<=T)))return [];
   return [{f,rings}];
  });
  if(C0.length!==1){inc('ambiguousCylinder');continue;}
  const P0=C0[0].rings[k],N=ctrl.n,grid1=grid(N,0);
  for(const f of T0){
   const t=f.surface,a=phase(t.x);
   if(norm(cross(s.a,t.a))>1e-11||norm(cross(sub(s.p,t.c),s.a))>T){inc('nonCoaxialTorus');continue;}
   let other=Df.flatMap(d=>{
    const P=points(d,t,s);
    if(!P)return [];
    const rim=stationSet(P,r);
    return rim.length>=9?[{d,P,rim}]:[];
   });
   if(other.length>1)other=other.filter(a=>a.d.edgeAnnotations.some(e=>e.id===r.tag));
   if(other.length!==1){inc('ambiguousTorus');continue;}
   const [{d,P,rim}]=other;
   if(!equal(test(P0,rim))){inc('differentSavedRings');continue;}
   const groups=[];
   for(const v of P){
    if(Math.abs(v.t-r.t)<=T&&Math.abs(v.r-r.r)<=T)continue;
    let q=groups.find(g=>Math.abs(g.t-v.t)<=T&&Math.abs(g.r-v.r)<=T);
    if(!q)groups.push(q={t:v.t,r:v.r,points:[]});
    q.points.push(v);
   }
   const hist={};
   for(const {points:P}of groups){
    const X=unique(P);
    if(X.length>=9&&equal(test(X,grid(X.length,a))))hist[X.length]=(hist[X.length]??0)+1;
   }
   const KS=Object.keys(hist).map(Number);
   if(KS.length!==1||hist[KS[0]]<2){inc('noIndependentTorusGrid');continue;}
   const K=KS[0],grid2=grid(K,a);
   const near=(u,v)=>2*r.r*Math.sin(angular(u,v)/2);
   const dis=grid1.map(u=>Math.min(...grid2.map(v=>near(u,v))));
   const lo=r.r*(1-Math.cos(Math.PI/N)),hi=r.r*(1-Math.cos(Math.PI/(N-1)));
   const merge=tol=>[...grid1.filter((u,i)=>dis[i]>tol),...grid2];
   const only1=test(P0,grid1),only2=test(P0,grid2),low=test(P0,merge(lo)),high=test(P0,merge(hi));
   const single=equal(only1)||equal(only2),pred=equal(low)&&equal(high);
   inc(single?'oneGridControl':pred?'bothGridsVerified':'declinedMerge');
   rows.push({file:Q.file,code:Q.code,cylinder:C.id,torus:f.id,edge:r.id,cylDisplay:C0[0].f.offset,torusDisplay:d.offset,
    cCount:N,tCount:K,independentTorusRows:hist[K],torusPhase:a,cylTrimPhase:r.phase,cylOppositeCount:ctrl.stored,
    onlyCylinder:only1,onlyTorus:only2,mergedLow:low,mergedHigh:high,single,pred,
    nearControl:equal(test(P0,merge(lo/2))),retainedCylinderStations:dis.filter(x=>x>lo).length});
  }
 }
}
for(const root of roots)for(const k of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(k)||k.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,k)),h=hash(bytes),targets=by.get(h);
 if(!targets)continue;
 by.delete(h);
 const all=P.streams(bytes,codec),source=Object.fromEntries(Object.entries(all).filter(([name])=>
  !/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(name)));
 const choice=P.extractPrimary(bytes,source,codec),X=P.assemble(source,choice.name,codec,{}),M=build(X.parsed);
 if(!M.faces.some(f=>f.surface.type==='torus'))continue;
 const Df=D.parseSLDPRT(bytes,codec.inflateRaw,codec.inflate).faces;
 for(const q of targets){
  const f=M.faces.find(f=>f.id===q.face);
  if(f)check(f,M,Df,q);
 }
}
console.log(JSON.stringify({missingFiles:by.size,counts,rows},null,2));
