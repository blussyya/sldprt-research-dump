'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [reader,root,census]=process.argv.slice(2).map(x=>p.resolve(x)),codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),D=require(p.join(reader,'src/display')),
 G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native')),
 J=require(p.join(reader,'src/brep/display-join'));
const {cross,sub,dot,norm,dist}=G,tau=2*Math.PI,T=2e-8,A=1e-4;
const report=JSON.parse(require('node:child_process').execFileSync('xz',['-dc',census]));
const row=report.rows.find(r=>r.file.startsWith('696d56a5')&&r.checks.some(v=>!v));
assert(row);
const hash=b=>createHash('sha256').update(b).digest('hex');
const f=fs.readdirSync(root,{recursive:true}).filter(v=>/\.sldprt$/i.test(v)).map(v=>p.join(root,v))
 .find(v=>hash(fs.readFileSync(v))===row.file);
assert(f);
const raw=fs.readFileSync(f),all=P.streams(raw,codec);
const streams=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
const which=P.extractPrimary(raw,streams,codec),X=P.assemble(streams,which.name,codec,{}),M=build(X.parsed);
const cylinder=M.faces.find(v=>v.id===row.face),C=cylinder.surface,Y=cross(C.a,C.x);
function circle(e){return e.curve.type==='trimmed'?e.curve.basis:e.curve;}
const R=cylinder.loops.flatMap(l=>l.coedges.map(a=>M.edges.get(a.edge))).map(e=>({e,c:circle(e)}))
 .sort((a,b)=>dot(sub(a.c.c,b.c.c),C.a));
assert.equal(R.length,2);
const half=R[row.checks.findIndex(v=>!v)],edge=half.e;
const torus=M.faces.find(f=>f.id!==cylinder.id&&f.loops.some(l=>l.coedges.some(q=>q.edge===edge.id))),S=torus.surface;
assert.equal(S.type,'torus');
const mod=x=>((x%tau)+tau)%tau;
const angular=(a,b)=>Math.abs(Math.atan2(Math.sin(a-b),Math.cos(a-b)));
const angle=v=>mod(Math.atan2(dot(v,Y),dot(v,C.x)));
const phase=angle(S.x);
const {faces}=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
function points(fr,S){
 const K=[];
 for(let i=0;i<fr.vertices.length;i+=3){
  const x=Array.from(fr.vertices.slice(i,i+3)),v=sub(x,C.p),res=J.residual(S,x);
  if(!Number.isFinite(res)||Math.abs(res)>T)return null;
  K.push({x,t:dot(v,C.a),radius:norm(cross(v,C.a)),a:angle(v)});
 }
 return K;
}
function unique(points){
 const R=[];
 for(const v of points)if(!R.some(q=>angular(q.a,v.a)<=A/4))R.push(v);
 return R;
}
function nearby(P,c){
 return P.filter(q=>Math.abs(q.t-dot(sub(c.c,C.p),C.a))<=T&&Math.abs(q.radius-c.r)<=T);
}
const find=(s,filters)=>{
 const candidates=faces.flatMap(f=>{
  const x=points(f,s);
  return x&&filters(f,x)?[{f,x}]:[];
 });
 assert.equal(candidates.length,1);
 return candidates[0];
};
const cyl=find(C,(f,p)=>R.every(r=>nearby(p,r.c).length)&&R.reduce((s,r)=>s+nearby(p,r.c).length,0)===p.length);
const tor=find(S,(f,p)=>f.edgeAnnotations.some(q=>q.id===edge.displayId)&&nearby(p,half.c).length);
const strata=[];
for(const r of tor.x){
 let q=strata.find(v=>Math.abs(v.t-r.t)<=T&&Math.abs(v.radius-r.radius)<=T);
 if(!q)strata.push(q={t:r.t,radius:r.radius,rows:[]});
 q.rows.push(r);
}
const rings=strata.filter(v=>Math.abs(v.t-dot(sub(half.c.c,C.p),C.a))>T).map(r=>unique(r.rows));
const N=row.checks.find(Boolean).n,K=rings[0].length;
assert(rings.every(r=>r.length===K));
const grid=(n,a)=>Array.from({length:n},(_,i)=>mod(a+i*tau/n));
const G1=grid(N,0),G2=grid(K,phase);
const nearest=(t,Q)=>Math.min(...Q.map(a=>angular(t,a)));
const ringErrors=rings.map(r=>Math.max(...r.map(v=>nearest(v.a,G2))));
const chord=(a,b)=>2*half.c.r*Math.sin(angular(a,b)/2);
const separation=G1.map(a=>Math.min(...G2.map(b=>chord(a,b))));
const tol=half.c.r*(1-Math.cos(Math.PI/N)),nextTol=half.c.r*(1-Math.cos(Math.PI/(N-1)));
const selected=separation.flatMap((d,i)=>d<=tol?[i]:[]);
const upperSelected=separation.flatMap((d,i)=>d<=nextTol?[i]:[]);
assert.deepEqual(selected,upperSelected);
const union=(a,b,threshold)=>{
 const chords=a.map(v=>Math.min(...b.map(w=>chord(v,w))));
 return [...a.filter((v,i)=>chords[i]>threshold),...b];
};
const prediction=union(G1,G2,tol);
const P1=unique(nearby(cyl.x,half.c)),P2=unique(nearby(tor.x,half.c));
const exact=(p,grid)=>({observed:p.length,predicted:grid.length,
 both:p.filter(v=>nearest(v.a,grid)<=A).length,covered:grid.filter(a=>p.some(v=>angular(v.a,a)<=A)).length,
 maxErrorRadians:Math.max(...p.map(v=>nearest(v.a,grid)))});
const shared=P1.map(q=>P2.filter(v=>angular(q.a,v.a)<=A));
assert(shared.every(a=>a.length===1));
const inside=selected.map(i=>separation[i]),outside=separation.filter((_,i)=>!selected.includes(i));
const controls={
 noOmissions:exact(P1,union(G1,G2,0)),
 torusPhaseHalfStep:exact(P1,union(G1,grid(K,phase+Math.PI/K),tol)),
 nextTorusCount:exact(P1,union(G1,grid(K+1,phase),tol))
};
console.log(JSON.stringify({file:row.file,code:row.code,cylinder:cylinder.id,torus:torus.id,edge:edge.id,
 radiusMetres:half.c.r,cylOffset:cyl.f.offset,torusOffset:tor.f.offset,
 nativeTorusPhaseRadians:phase,nativeTorusAxisDot:dot(C.a,S.a),interiorTorusRingCount:rings.length,
 observedCylinderCount:N,observedTorusCount:K,interiorTorusRingMaxErrorsRadians:ringErrors,
 omittedCylinderStations:selected,largestOmittedSeparationMetres:Math.max(...inside),
 nearestRetainedSeparationMetres:Math.min(...outside),computedChordDeviationRangeMetres:[tol,nextTol],
 cylinderRing:exact(P1,prediction),torusRing:exact(P2,prediction),controls,
 bitExactSharedPositions:P1.filter((q,i)=>q.x.every((v,j)=>Object.is(v,shared[i][0].x[j]))).length,
 largestBetweenFaceErrorMetres:Math.max(...P1.map((q,i)=>dist(q.x,shared[i][0].x)))},null,2));
