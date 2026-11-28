// Claims 2 and 3 on one blend surface that carries two faces.
// Fits the blend for each face (Fit.blendSurface, current fit.js), then fits each SP_CURVE edge on the
// blend four ways: {fit of face A (the first face, which the old resolve reused), fit of the edge's own
// face} x {fit.js before 32426cb (old reanchor), fit.js of 32426cb (new reanchor)}.
// Each result is checked with my own evaluator (exactblend.js), not with the fit's own number:
//   pipe   | |X - c| - r |, c the spine point of X's section     (on the true blend)
//   frac   the angle fraction from support 0 (inside [0, 1] = between the contacts)
//   nbr    distance to the edge's other face's surface (exact surfaces), or its pipe residual (a blend)
//   cont   for contact edges (2D v constant at 0 or 1): distance to the nearer exact contact point
//   ends   distance from the curve's ends to the edge's vertices
// "true error" = max(pipe, nbr, cont, ends) over the samples.
// Claim 3: for contact edges, which fit boundary (v = 0 / v = 1) the vertices are on, against the 2D v,
// and against my exact contacts (support 0 / support 1).
// Control: a point built on the exact blend reads 0; the same moved 1e-8 m along the pipe normal reads 1e-8.
// A blend with one face gets only the two 'own' runs (used for claim 3 on single-face blends).
// usage: node claim23_multiface.js <blend node> <out.json> [samples per edge, default 32]
const P='/home/user/sldprt-research-dump/knowledge/evidence/scripts/blind-EXP119-121/prove/';
const node=+process.argv[2],out=process.argv[3],NS=+(process.argv[4]||32);
const S=require(P+'conv-32426cb/src'),N=require(P+'conv-32426cb/src/brep/native'),G=require(P+'conv-32426cb/src/geom/eval');
const FitNew=require(P+'conv-32426cb/src/brep/fit'),FitOld=require(P+'conv-ab2214a/src/brep/fit'),fs=require('fs');
const X=require('./exactblend')(G);
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const faces=M.faces.filter(f=>f.surface.type==='blend'&&f.surface.node===node);if(faces.length<1)throw Error('blend '+node+' has no face');
const s=faces[0].surface,base=c=>c&&c.type==='trimmed'?c.basis:c;
const blendish=q=>q.type==='blend'||q.type==='blendBound'||(q.type==='offset'&&blendish(q.basis));
const res={node,faces:faces.map(f=>f.id),fits:{},edges:[],control:{}};
// control on the measure
{const sp=base(s.spine),m=sp.chart[Math.floor(sp.chart.length/2)],c=X.spinePoint(s,m),sec=X.section(s,c.p),a1=G.sub(sec.P1,c.p),a2=G.sub(sec.P2,c.p),ax=G.unit(G.cross(a1,a2));
 const tot=Math.atan2(G.dot(G.cross(a1,a2),ax),G.dot(a1,a2)),Q=G.add(c.p,G.rotate(a1,ax,0.4*tot)),Qo=G.add(Q,G.mul(G.unit(G.sub(Q,c.p)),1e-8));
 res.control={onBlend:X.frac(s,Q).pipe,frac04:X.frac(s,Q).f,moved1e8:X.frac(s,Qo).pipe};}
console.log('control',JSON.stringify(res.control));
const fits={};
for(const f of faces){const t=process.cpuUsage();const r=FitNew.blendSurface(s,f,M,{tolerance:1e-8});const cpu=(process.cpuUsage(t).user)/1e6;
  fits[f.id]=r.surface;res.fits[f.id]={uRange:r.uRange,error:r.error,cpuS:cpu,nu:r.surface.ctrl.length};
  // the fit's v = 0 / v = 1 rows against my exact contacts, at 9 sections
  let b0=0,b1=0,bp=0;for(let k=0;k<=8;k++){const A=G.bsplineSurface(r.surface,k/8,0).p,Z=G.bsplineSurface(r.surface,k/8,1).p,fa=X.frac(s,A),fz=X.frac(s,Z),Mid=X.frac(s,G.bsplineSurface(r.surface,k/8,0.37).p);
    b0=Math.max(b0,fa.dP1);b1=Math.max(b1,fz.dP2);bp=Math.max(bp,Math.abs(Mid.pipe));}
  res.fits[f.id].v0RowToSupport0Contact=b0;res.fits[f.id].v1RowToSupport1Contact=b1;res.fits[f.id].midPipe=bp;
  console.log('fit face',f.id,JSON.stringify(res.fits[f.id]));}
// Where the blend's spine (or a zero-radius support's) runs on blends, my exact evaluator nests and takes
// about a second a point. There the converter's fitted spine stands in, after I check it against my exact
// spine at 6 points (res.standIn).
const spOf=b=>b.spine.type==='trimmed'?b.spine.basis:b.spine;
if(s.surfaces.some(blendish)||(spOf(s).surfaces||[]).some(blendish)){
  const reg=[[s,FitNew.spineOf(s,1e-8).curve]];
  for(const q of s.surfaces)if(q.type==='blend'&&Math.abs(q.range[0])<1e-12&&Math.abs(q.range[1])<1e-12)reg.push([q,FitNew.spineOf(q,1e-10).curve]);
  res.standIn=[];
  for(const [B,c] of reg){const [a,b]=G.curveRange(c);let m=0;
    for(let k=0;k<=5;k++){const Q=G.bsplineCurve(c,a+(b-a)*(0.05+0.9*k/5)).p,E=X.spinePoint(B,Q);m=Math.max(m,G.dist(E.p,Q));}
    X.useSpineCurve(B,c);res.standIn.push({blend:B.node,maxToExactSpine:m});}
  console.log('stand-in spines',JSON.stringify(res.standIn));
}
const faceA=faces[0].id;
function nbrSurface(e,fid){const other=(e.pcurves||[]).map(pc=>pc.face).find(x=>x!==fid);const F=M.faces.find(g=>g.id===other);return F?F.surface:null;}
function check(r,e,fid,contact){
  const ns=nbrSurface(e,fid);let pipe=0,nbr=0,cont=0,fmin=Infinity,fmax=-Infinity,near=null;
  for(let k=0;k<=NS;k++){const Q=G.curvePoint(r.curve,r.t0+(r.t1-r.t0)*k/NS),f=X.frac(s,Q);
    pipe=Math.max(pipe,Math.abs(f.pipe));fmin=Math.min(fmin,f.f);fmax=Math.max(fmax,f.f);
    if(contact)cont=Math.max(cont,Math.min(f.dP1,f.dP2));
    if(ns){if(ns.type==='blend')nbr=Math.max(nbr,Math.abs(X.frac(ns,Q).pipe));
      else{let u=G.surfaceInverse(ns,Q,near),E=G.surfaceEval(ns,u.u,u.v);const n=G.unit(G.cross(E.du,E.dv)),off=G.norm(G.sub(G.sub(Q,E.p),G.mul(n,G.dot(G.sub(Q,E.p),n))));
        if(off>1e-10){u=G.surfaceInverse(ns,Q,null);E=G.surfaceEval(ns,u.u,u.v);}near={u:u.u,v:u.v};nbr=Math.max(nbr,G.dist(Q,E.p));}}}
  const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p;
  const ends=Math.max(G.dist(G.curvePoint(r.curve,r.t0),p0),G.dist(G.curvePoint(r.curve,r.t1),p1));
  return {fitError:r.error,pipe,nbr,cont,ends,frac:[fmin,fmax],trueError:Math.max(pipe,nbr,cont,ends),nbrType:ns?ns.type+(ns.node||''):null};
}
// boundary distance as reanchor measures it (256 samples along u, no refinement) and refined
function boundaryDist(fit,q,w){let b=Infinity,bt=0;for(let i=0;i<=256;i++){const d=G.dist(G.bsplineSurface(fit,i/256,w).p,q);if(d<b){b=d;bt=i/256;}}
  let h=1/256;for(let k=0;k<60;k++){for(const t of [bt-h,bt+h]){if(t<0||t>1)continue;const d=G.dist(G.bsplineSurface(fit,t,w).p,q);if(d<b){b=d;bt=t;}}h/=2;}return b;}
for(const f of faces){
  for(const l of f.loops)for(const co of l.coedges){const e=M.edges.get(co.edge),c=base(e.curve);
    if(!c||c.type!=='spcurve'||c.surface!==s||!e.v)continue;
    const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p;
    const fo={tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
    const [d,z]=G.curveRange(c.c2),vs=[],us=[];for(let i=0;i<=24;i++){const q=G.curvePoint(c.c2,d+(z-d)*i/24);us.push(q[0]);vs.push(q[1]);}
    const vSpan=Math.max(...vs)-Math.min(...vs),uSpan=Math.max(...us)-Math.min(...us),v2d=(Math.max(...vs)+Math.min(...vs))/2;
    const contact=vSpan<1e-3&&Math.min(v2d,1-v2d)<1e-2;
    const row={edge:e.id,face:f.id,onFirstFace:f.id===faceA,uSpan,vSpan,v2d:contact?v2d:null,kind:uSpan<1e-3?'section':vSpan<1e-3?'contact':'diagonal',tolerance:e.tolerance,runs:{}};
    const runs=(faces.length>1?[['old:fitA',FitOld,fits[faceA]],['new:fitA',FitNew,fits[faceA]]]:[]).concat([['old:own',FitOld,fits[f.id]],['new:own',FitNew,fits[f.id]]]);
    for(const [name,F,fit] of runs){const t=Date.now();
      try{const r=F.edgeCurve(e,{...c,surface:fit},p0,p1,fo);row.runs[name]={...check(r,e,f.id,contact),ms:Date.now()-t};}
      catch(err){row.runs[name]={error:err.message};}}
    if(contact){const own=fits[f.id],ex=[p0,p1].map(q=>X.frac(s,q));
      row.claim3={v2d,toFitV0:[p0,p1].map(q=>boundaryDist(own,q,0)),toFitV1:[p0,p1].map(q=>boundaryDist(own,q,1)),
        toSupport0Contact:ex.map(x=>x.dP1),toSupport1Contact:ex.map(x=>x.dP2),fracAtVertices:ex.map(x=>x.f)};}
    res.edges.push(row);
    console.log('edge',e.id,'face',f.id,row.kind,contact?'v2d='+v2d.toFixed(6):'','|',Object.entries(row.runs).map(([k,v])=>k+' '+(v.error?'ERR '+v.error:('fit '+v.fitError.toExponential(2)+' true '+v.trueError.toExponential(2)+' (pipe '+v.pipe.toExponential(1)+' nbr '+v.nbr.toExponential(1)+' cont '+v.cont.toExponential(1)+' ends '+v.ends.toExponential(1)+' frac '+v.frac.map(x=>x.toFixed(3)).join('..')+')'))).join(' | '));
    if(row.claim3)console.log('   claim3',JSON.stringify(row.claim3));
  }}
// Claim 5 on this blend: Parasolid's 2D u at the SP_CURVE ends against spine arc length. With a stand-in
// spine: Gauss-Legendre on it between the ends' spine feet (it is within res.standIn of the exact spine).
{const sc=spOf(s),stand=(res.standIn||[]).length?FitNew.spineOf(s,1e-8).curve:null;
 if(stand){const pts=[],seen=new Set();
  for(const e of M.edges.values())for(const c of [e.curve,...(e.pcurves||[]).map(x=>x.curve)]){if(!c||seen.has(c)||c.type!=='trimmed'||c.basis.type!=='spcurve'||c.basis.surface!==s)continue;seen.add(c);
    for(const [t,P] of [[c.t0,c.p0],[c.t1,c.p1]]){const q=G.bsplineCurve(c.basis.c2,t).p,f=X.frac(s,P),sp=X.spinePoint(s,P);pts.push({edge:e.id,u:q[0],v:q[1],f:f.f,t:sp.t});}}
  const gl=[[-0.9061798459386640,0.2369268850561891],[-0.5384693101056831,0.4786286704993665],[0,0.5688888888888889],[0.5384693101056831,0.4786286704993665],[0.9061798459386640,0.2369268850561891]];
  const len=(t0,t1)=>{let L=0;const n=200;for(let k=0;k<n;k++){const x0=t0+(t1-t0)*k/n,x1=t0+(t1-t0)*(k+1)/n;for(const [z,w] of gl)L+=w*(x1-x0)/2*G.norm(G.bsplineCurve(stand,(x0+x1)/2+(x1-x0)/2*z).d);}return L;};
  pts.sort((a,b)=>a.t-b.t);for(const q of pts)q.s=len(pts[0].t,q.t);
  const n=pts.length,ms=pts.reduce((z,q)=>z+q.s,0)/n,mu=pts.reduce((z,q)=>z+q.u,0)/n;let sxx=0,sxy=0;for(const q of pts){sxx+=(q.s-ms)**2;sxy+=(q.s-ms)*(q.u-mu);}const a=sxy/sxx;
  res.claim5u={slope:a,resid:Math.max(...pts.map(q=>Math.abs(q.u-mu-a*(q.s-ms)))),pts};
  console.log('claim5 u on',node,'slope',a.toFixed(7),'resid',res.claim5u.resid.toExponential(2));
  for(const q of pts)console.log('  edge',q.edge,'s',q.s.toFixed(7),'u',q.u.toFixed(7),'u-s',(q.u-q.s).toExponential(4),'v',q.v.toFixed(5),'frac',q.f.toFixed(5));
  for(let k=1;k<n;k++)if(pts[k].s-pts[k-1].s>1e-3)console.log('  local du/ds',pts[k-1].edge,'->',pts[k].edge,((pts[k].u-pts[k-1].u)/(pts[k].s-pts[k-1].s)).toFixed(6),'over',(pts[k].s-pts[k-1].s).toExponential(3),'m');
 }}
fs.writeFileSync(out,JSON.stringify(res));
