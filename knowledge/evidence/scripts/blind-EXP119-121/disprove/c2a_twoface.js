// NOTE: the run was cut off by a machine restart before its last line (11197, 32426cb, own fit); c3b_sideways.js has that case. sup1 here uses clamped B-surface distances; c3b uses the exact contact point instead.
// Claims 2 and 3 on blend 15483 (faces 13093, 13171). Fits the blend once per face, then fits each
// SP_CURVE edge on it four ways: {first face's fit, own face's fit} x {reanchor of ab2214a, of 32426cb}.
// The fit's own error is printed next to independent checks at 101 points per edge:
//   pipe   | |X - spine(t)| - r |  (on the exact rolling-ball pipe; spine fitted to 1e-9 m)
//   sup0/1 distance to support 0 (offset 15507) and to the curve support 1 stands for (on offset 15921 and B-surface 15500)
//   fin    distance to the edge's other fin's exact surface (the face it shares with the blend face)
//   v0/v1  distance to the vertices
const {load,FACE}=require('./lib');
const {M,G}=load(FACE,'conv-32426cb');
const FitN=require('./conv-32426cb/src/brep/fit'),FitO=require('./conv-ab2214a/src/brep/fit');
const B=M.faces.find(f=>f.id===13093).surface,r=Math.abs(B.range[0]);
const order=M.faces.filter(f=>f.surface===B).map(f=>f.id);console.log('faces on blend',B.node,'in N.faces order',order.join(','),'-> first face',order[0]);
const fits={};
for(const fid of order){const t=Date.now();const R=FitN.blendSurface(B,M.faces.find(f=>f.id===fid),M,{tolerance:1e-8});
  fits[fid]=R;console.log('fit for face',fid,'ms',Date.now()-t,'error',R.error.toExponential(2),'spine range',R.uRange.map(x=>x.toFixed(4)).join('..'),'ctrl',R.surface.ctrl.length+'x'+R.surface.ctrl[0].length);}
const sp=FitN.spineOf(B,1e-8).curve;
const sup0=B.surfaces[0],z1=B.surfaces[1];   // z1: zero-radius blend 15482
const dZ=x=>Math.max(...z1.surfaces.map(q=>Math.abs(G.surfaceDistance(q,x).d)));
function check(e,res,face){
  const N=100;let pipe=0,s0=0,s1=Infinity,s1max=0,s0min=Infinity,fin=0,inSec=0;
  const fins=(e.pcurves||[]).filter(pc=>pc.face!==face).map(pc=>{let k=pc.curve;if(k.type==='trimmed')k=k.basis;return k.type==='spcurve'&&k.surface.type!=='blend'?k.surface:null;}).filter(Boolean);
  for(let i=0;i<=N;i++){const X=G.curvePoint(res.curve,res.t0+(res.t1-res.t0)*i/N),pr=G.curveProject(sp,X);
    pipe=Math.max(pipe,Math.abs(pr.d-r));const a=Math.abs(G.surfaceDistance(sup0,X).d),b=dZ(X);s0=Math.max(s0,a);s0min=Math.min(s0min,a);s1max=Math.max(s1max,b);
    for(const S of fins)fin=Math.max(fin,Math.abs(G.surfaceDistance(S,X).d));}
  const P=e.v.map(id=>M.vertices.get(id).p),E0=G.curvePoint(res.curve,res.t0),E1=G.curvePoint(res.curve,res.t1);
  return 'pipe '+pipe.toExponential(1)+' sup0 max '+s0.toExponential(1)+' sup1 max '+s1max.toExponential(1)+(fins.length?' fin '+fin.toExponential(1):'')+' ends '+G.dist(E0,P[0]).toExponential(1)+'/'+G.dist(E1,P[1]).toExponential(1);
}
for(const fid of order){const f=M.faces.find(x=>x.id===fid);
  for(const l of f.loops)for(const co of l.coedges){const e=M.edges.get(co.edge);let c=e.curve;if(c.type==='trimmed')c=c.basis;
    if(c.type!=='spcurve'||c.surface!==B)continue;
    const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p,fo={tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
    const [a,z]=G.curveRange(c.c2),vv=G.curvePoint(c.c2,a)[1];
    for(const [fl,Fit] of [['fit.js ab2214a',FitO],['fit.js 32426cb',FitN]])for(const which of (fid===order[0]?[fid]:[order[0],fid])){
      let res,msg;try{res=Fit.edgeCurve(e,{...c,surface:fits[which].surface},p0,p1,fo);msg='fit error '+res.error.toExponential(2)+' | '+check(e,res,fid);}catch(x){msg='threw '+x.message;}
      console.log('edge',e.id,'face',fid,'2D v',vv.toFixed(3),'|',fl,'on fit of face',which,which===order[0]?'(first)':'(own)','|',msg);}}}
