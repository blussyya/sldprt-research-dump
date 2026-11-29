// Probe: edge 11180 (blend 15483, face 13093) starts on the fit's v = 1 row 4.9e-8 m from the exact contact
// (claim3_rows.js), while the dense row check found at most 1.7e-8 m on that row. Where is the curve's start
// on the row, and what do the row and my evaluator say around it, with the stand-in spine and without it?
// usage: node claim3_probe.js <out.json>
const P='/home/user/sldprt-research-dump/knowledge/evidence/scripts/blind-EXP119-121/prove/',out=process.argv[2];
const S=require(P+'conv-32426cb/src'),N=require(P+'conv-32426cb/src/brep/native'),G=require(P+'conv-32426cb/src/geom/eval'),Fit=require(P+'conv-32426cb/src/brep/fit'),fs=require('fs');
const X=require('./exactblend')(G);
const M=N.build(S.readBrep(fs.readFileSync('/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt')).parsed);
const face=M.faces.find(f=>f.id===13093),s=face.surface,F=Fit.blendSurface(s,face,M,{tolerance:1e-8}).surface,res={};
const sp=Fit.spineOf(s,1e-8).curve,b82=s.surfaces[1],sp82=Fit.spineOf(b82,1e-10).curve;
const e=M.edges.get(11180),c=e.curve.type==='trimmed'?e.curve.basis:e.curve,p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p;
const r=Fit.edgeCurve(e,{...c,surface:F},p0,p1,{tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)});
const Q=G.curvePoint(r.curve,r.t0),row=u=>G.bsplineSurface(F,u,1).p;
let bu=0,bd=Infinity;for(let i=0;i<=4000;i++){const d=G.dist(row(i/4000),Q);if(d<bd){bd=d;bu=i/4000;}}
let h=1/4000;for(let it=0;it<60;it++){for(const u of [bu-h,bu+h]){if(u<0||u>1)continue;const d=G.dist(row(u),Q);if(d<bd){bd=d;bu=u;}}h/=2;}
res.start={u:bu,curveToRow:bd,dToVertex0:G.dist(Q,p0)};
// row error around bu, stand-in spines on
X.useSpineCurve(s,sp);X.useSpineCurve(b82,sp82);
res.scan=[];for(const du of [-0.01,-0.003,-0.001,-1e-4,0,1e-4,1e-3,3e-3,0.01]){const u=Math.min(1,Math.max(0,bu+du)),f=X.frac(s,row(u));res.scan.push({u,dP2:f.dP2,dP1:f.dP1,pipe:f.pipe,frac:f.f});}
res.vertex0=(()=>{const f=X.frac(s,p0);return {dP2:f.dP2,pipe:f.pipe,frac:f.f};})();
// the same points with my exact spines (no stand-in)
X.useSpineCurve(s,null);X.useSpineCurve(b82,null);
res.exact={start:(()=>{const f=X.frac(s,row(bu));return {dP2:f.dP2,pipe:f.pipe,frac:f.f};})(),vertex0:(()=>{const f=X.frac(s,p0);return {dP2:f.dP2,pipe:f.pipe,frac:f.f};})()};
fs.writeFileSync(out,JSON.stringify(res,null,1));console.log(JSON.stringify(res,null,1));
