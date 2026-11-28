// Claims 2 and 3, the reference check. A point can be within 1e-8 m of both the pipe and a support
// and still be micrometres sideways from the line where they touch (the two surfaces are tangent
// there), so pipe and support distances can't show a contact curve in the wrong place. Here the
// reference is the exact contact point: nearest spine point c, then Fit.contact(b, k, c).
//  (1) the fitted blend's boundary rows v=0 and v=1, for each face's fit, at 2001 u values
//  (2) the contact edges fitted on their own face's fit by 32426cb's reanchor, at 201 points, and
//      the edge's vertices themselves (control: the vertices are Parasolid's own points on the contact)
const {load,FACE}=require('./lib');
const {M,G}=load(FACE,'conv-32426cb');const Fit=require('./conv-32426cb/src/brep/fit');
const B=M.faces.find(f=>f.id===13093).surface;
const sp=Fit.spineOf(B,1e-8).curve;const cache=new Map();
const ref=(X,k)=>{const t=G.curveProject(sp,X).t,c=G.curvePoint(sp,t);return Fit.contact(B,k,c,cache);};
const fits={};
for(const fid of [13093,13171]){const R=Fit.blendSurface(B,M.faces.find(f=>f.id===fid),M,{tolerance:1e-8});fits[fid]=R.surface;
  for(const v of [0,1]){const k=v;   // the fit's row v=0 is built from support 0's contact, v=1 from support 1's
    let mx=0,at=0;for(let i=0;i<=2000;i++){const X=G.surfaceEval(R.surface,i/2000,v).p,d=G.dist(X,ref(X,k));if(d>mx){mx=d;at=i/2000;}}
    console.log('fit of face',fid,'row v='+v,'(support',k+') max distance to exact contact',mx.toExponential(2),'m at u',at.toFixed(4),'| fit error',R.error.toExponential(2));}}
// contact edges: Parasolid v=1 is on support 0 for this blend, v=0 on support 1 (c3a, vertex distances)
for(const [eid,fid,k] of [[11178,13093,0],[11180,13093,1],[11196,13171,0],[11197,13171,1]]){
  const e=M.edges.get(eid);let c=e.curve;if(c.type==='trimmed')c=c.basis;
  const P=e.v.map(v=>M.vertices.get(v).p),fo={tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
  const res=Fit.edgeCurve(e,{...c,surface:fits[fid]},P[0],P[1],fo);
  let mx=0;for(let i=0;i<=200;i++){const X=G.curvePoint(res.curve,res.t0+(res.t1-res.t0)*i/200);mx=Math.max(mx,G.dist(X,ref(X,k)));}
  console.log('edge',eid,'(face',fid+', on support',k+'): fit error',res.error.toExponential(2),'| max distance to exact contact',mx.toExponential(2),'| vertices to exact contact',P.map(p=>G.dist(p,ref(p,k)).toExponential(1)).join(' '),'tol',e.tolerance,'vertex tol',fo.vertexTolerance.join(' '));}
