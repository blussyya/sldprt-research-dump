// Claims 2 and 3, follow-up on blend 15483 (faces 13093, 13171).
// 1. Where the vertices of each face's SP_CURVE edges sit on the spine (the converter's spine parameter,
//    which the fits' uRange uses), against each face's fit range (claim 2: outside fit A?).
// 2. The fits' contact rows (v = 0, v = 1) against my exact contacts, densely (801 sections), and the
//    pipe residual at v = 0.5. blendSurface's own check measures only the pipe residual, which a point
//    slid along the section arc does not change.
// 3. The contact edges refitted with 32426cb (new reanchor, own face's fit): distance of 201 samples to the
//    exact contact, and the fit row's own distance at the worst sample's section.
// Control: a point on the exact contact reads 0; the same moved 1e-8 m along the arc reads 1e-8.
// usage: node claim3_rows.js <out.json>
const P='/home/user/sldprt-research-dump/knowledge/evidence/scripts/blind-EXP119-121/prove/',out=process.argv[2];
const S=require(P+'conv-32426cb/src'),N=require(P+'conv-32426cb/src/brep/native'),G=require(P+'conv-32426cb/src/geom/eval'),Fit=require(P+'conv-32426cb/src/brep/fit'),fs=require('fs');
const X=require('./exactblend')(G);
const M=N.build(S.readBrep(fs.readFileSync('/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt')).parsed);
const faces=M.faces.filter(f=>f.surface.node===15483),s=faces[0].surface,base=c=>c&&c.type==='trimmed'?c.basis:c,res={};
const fits={};for(const f of faces){const r=Fit.blendSurface(s,f,M,{tolerance:1e-8});fits[f.id]=r;}
const sp=Fit.spineOf(s,1e-8).curve,b82=s.surfaces[1],sp82=Fit.spineOf(b82,1e-10).curve;
// stand-ins, checked against my exact spine
res.standIn=[];for(const [B,c] of [[s,sp],[b82,sp82]]){const [a,b]=G.curveRange(c);let m=0;
  for(let k=0;k<=5;k++){const Q=G.bsplineCurve(c,a+(b-a)*(0.05+0.9*k/5)).p;m=Math.max(m,G.dist(X.spinePoint(B,Q).p,Q));}X.useSpineCurve(B,c);res.standIn.push({blend:B.node,max:m});}
console.log('stand-ins',JSON.stringify(res.standIn));
// control
{const c=X.spinePoint(s,G.bsplineSurface(fits[faces[0].id].surface,0.5,0.5).p),sec=X.section(s,c.p),a1=G.sub(sec.P1,c.p),a2=G.sub(sec.P2,c.p),ax=G.unit(G.cross(a1,a2)),r=X.radius(s);
 const Q=G.add(c.p,G.rotate(a1,ax,1e-8/r));res.control={onContact:X.frac(s,sec.P1).dP1,movedAlongArc1e8:X.frac(s,Q).dP1};console.log('control',JSON.stringify(res.control));}
// 1. vertices against fit ranges
res.vertices=[];
for(const f of faces)for(const l of f.loops)for(const co of l.coedges){const e=M.edges.get(co.edge),c=base(e.curve);if(!c||c.type!=='spcurve'||c.surface!==s||!e.v)continue;
  const ts=e.v.map(v=>X.spinePoint(s,M.vertices.get(v).p).t);
  const row={edge:e.id,face:f.id,t:ts,inFit:Object.fromEntries(faces.map(g=>[g.id,ts.map(t=>t>=fits[g.id].uRange[0]-1e-12&&t<=fits[g.id].uRange[1]+1e-12)]))};
  res.vertices.push(row);console.log('edge',e.id,'face',f.id,'vertex spine t',ts.map(t=>t.toFixed(5)).join(','),'fit ranges',faces.map(g=>g.id+':'+fits[g.id].uRange.map(x=>x.toFixed(5)).join('..')).join(' '),'inside',JSON.stringify(row.inFit));}
// 2. dense rows
res.rows={};
for(const f of faces){const F=fits[f.id].surface;let m0=0,m1=0,mp=0,at0=0,at1=0;
  for(let k=0;k<=800;k++){const u=k/800,A=X.frac(s,G.bsplineSurface(F,u,0).p),Z=X.frac(s,G.bsplineSurface(F,u,1).p),Mi=X.frac(s,G.bsplineSurface(F,u,0.5).p);
    if(A.dP1>m0){m0=A.dP1;at0=u;}if(Z.dP2>m1){m1=Z.dP2;at1=u;}mp=Math.max(mp,Math.abs(Mi.pipe),Math.abs(A.pipe),Math.abs(Z.pipe));}
  res.rows[f.id]={v0ToContact0:m0,atU:at0,v1ToContact1:m1,atU1:at1,pipeMax:mp,fitError:fits[f.id].error,sections:F.ctrl.length};
  console.log('fit',f.id,JSON.stringify(res.rows[f.id]));}
// 3. contact edges
res.edges=[];
for(const f of faces)for(const l of f.loops)for(const co of l.coedges){const e=M.edges.get(co.edge),c=base(e.curve);if(!c||c.type!=='spcurve'||c.surface!==s||!e.v)continue;
  const vs=c.c2.ctrl.map(z=>z[1]);if(Math.max(...vs)-Math.min(...vs)>1e-3)continue;
  const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p,F=fits[f.id].surface;
  const r=Fit.edgeCurve(e,{...c,surface:F},p0,p1,{tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)});
  let worst={d:0};const prof=[];
  for(let k=0;k<=200;k++){const Q=G.curvePoint(r.curve,r.t0+(r.t1-r.t0)*k/200),fr=X.frac(s,Q),d=Math.min(fr.dP1,fr.dP2);prof.push(d);if(d>worst.d)worst={d,k,Q,side:fr.dP1<fr.dP2?0:1};}
  // the fit row's own distance at the worst sample's section: nearest point of the row to Q, against the exact contact
  const w=worst.side,row=u=>G.bsplineSurface(F,u,w).p;let bu=0,bd=Infinity;for(let i=0;i<=2000;i++){const d=G.dist(row(i/2000),worst.Q);if(d<bd){bd=d;bu=i/2000;}}
  let h=1/2000;for(let it=0;it<50;it++){for(const u of [bu-h,bu+h]){if(u<0||u>1)continue;const d=G.dist(row(u),worst.Q);if(d<bd){bd=d;bu=u;}}h/=2;}
  const rf=X.frac(s,row(bu)),rowErr=w?rf.dP2:rf.dP1;
  const vt=e.v.map(v=>M.vertices.get(v).tolerance),vOff=[p0,p1].map(q=>{const fr=X.frac(s,q);return Math.min(fr.dP1,fr.dP2);});
  const ent={edge:e.id,face:f.id,fitError:r.error,maxToContact:worst.d,atSample:worst.k,rowErrAtWorst:rowErr,curveToRowAtWorst:bd,ends:[G.dist(G.curvePoint(r.curve,r.t0),p0),G.dist(G.curvePoint(r.curve,r.t1),p1)],vertexOffContact:vOff,vertexTol:vt,edgeTol:e.tolerance,
    over1e8:prof.filter(d=>d>1e-8).length};
  res.edges.push(ent);console.log('contact edge',JSON.stringify(ent));}
fs.writeFileSync(out,JSON.stringify(res));
