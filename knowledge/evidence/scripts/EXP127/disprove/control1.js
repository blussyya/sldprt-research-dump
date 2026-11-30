// Controls for the own evaluator and solver:
// (a) own NURBS evaluator vs the converter's surfaceEval on the supports (must agree to ~1e-15 m)
// (b) spine chart points: their feet distances to each support (gives the offset signs; chart
//     points are Parasolid's own, so they should be r from both supports to the chart's precision)
// (c) own ball solve at stations through the chart points: residual, centre vs chart point
// usage: node control1.js <converter root> <part> <faceId>
const fs=require('fs');const [R,part,fid]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const G=require(R+'/src/geom/eval');const {surf,dist,sub,unit,norm,dot}=require('./nurbs');const {blendSolver,sheet,foot}=require('./exact');
const f=N.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);
// (a)
const bs=[];const walk=S=>{if(!S)return;if(S.type==='bspline')bs.push(S);if(S.type==='offset')walk(S.basis);if(S.type==='blend')S.surfaces.forEach(walk);};b.surfaces.forEach(walk);
let mp=0,md=0;for(const S of bs){const nu=S.ctrl.length-1,nv=S.ctrl[0].length-1;
  for(let k=0;k<400;k++){const u=S.ku[S.du]+(S.ku[nu+1]-S.ku[S.du])*Math.random(),v=S.kv[S.dv]+(S.kv[nv+1]-S.kv[S.dv])*Math.random();
    const a=surf(S,u,v),g=G.surfaceEval(S,u,v);mp=Math.max(mp,dist(a.p,g.p));md=Math.max(md,dist(a.du,g.du)/norm(g.du),dist(a.dv,g.dv)/norm(g.dv));}}
console.log('(a) own vs converter evaluator on',bs.length,'B-surfaces: max point diff',mp.toExponential(2),'m, max rel derivative diff',md.toExponential(2));
// (b)
let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const sheets=b.surfaces.map(S=>{try{return sheet(S);}catch(e){return null;}});
const a=[null,null];
for(const [k,q] of sp.chart.entries()){const ds=sheets.map((sh,i)=>{if(!sh)return null;const ft=foot(sh,q);return ft;});
  console.log('(b) chart',k,ds.map((ft,i)=>ft?'d'+i+'='+ft.d.toExponential(6)+(ft.out?' OUT':''):'crease').join(' '));
  ds.forEach((ft,i)=>{if(ft&&a[i]===null)a[i]=Math.sign(ft.d)*r;});}
console.log('offset signs a =',a);
for(const L of [sp.start,sp.end])if(L){console.log('limit',L.type,'hvec',JSON.stringify(L.hvec));
  for(const q of L.hvec){const ds=sheets.map(sh=>sh?foot(sh,q):null);console.log('   point',q.map(x=>x.toFixed(9)).join(','),ds.map((ft,i)=>ft?'d'+i+'-a='+(ft.d-a[i]).toExponential(3)+' n'+i+'='+ft.n.map(x=>x.toFixed(6)):'').join(' '));
    if(ds[0]&&ds[1])console.log('   angle between normals (rad)',Math.acos(Math.min(1,Math.abs(dot(ds[0].n,ds[1].n)))).toExponential(3));}}
fs.writeFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/signs-${fid}.json`,JSON.stringify(a));
// (c)
const Sv=blendSolver(b.surfaces,r,a);
for(let k=0;k+1<sp.chart.length;k++){const q=sp.chart[k],T=unit(sub(sp.chart[k+1],q));
  try{const B=Sv.ball(q,T);console.log('(c) chart',k,'res',B.res.toExponential(2),'it',B.it,'|c-chart|',dist(B.c,q).toExponential(3),'|P0-P1|',dist(B.P[0],B.P[1]).toExponential(3),'|c-P0|-r',(dist(B.c,B.P[0])-r).toExponential(2),'|c-P1|-r',(dist(B.c,B.P[1])-r).toExponential(2),B.out?'OUT':'');}
  catch(e){console.log('(c) chart',k,'fail',e.message);}}
// (d) own extension vs converter extension, at points past the knot range
{let mp=0,md=0;for(const S of bs){const nu=S.ctrl.length-1,nv=S.ctrl[0].length-1,U0=S.ku[S.du],U1=S.ku[nu+1],V0=S.kv[S.dv],V1=S.kv[nv+1];
  for(let k=0;k<400;k++){const u=U0+(U1-U0)*(Math.random()*1.6-0.3),v=V0+(V1-V0)*(Math.random()*1.6-0.3);
    const a=surf(S,u,v),g=G.surfaceEval(S,u,v);mp=Math.max(mp,dist(a.p,g.p));md=Math.max(md,dist(a.du,g.du)/norm(g.du),dist(a.dv,g.dv)/norm(g.dv));}}
console.log('(d) own vs converter extension past the knot range: max point diff',mp.toExponential(2),'m, rel derivative diff',md.toExponential(2));}

// (e) a crease support: its own spine chart points must lie on both of its sheets
b.surfaces.forEach((S,i)=>{if(!(S.type==='blend'&&Math.abs(S.range[0])<1e-12))return;let k=S.spine;if(k.type==='trimmed')k=k.basis;
  const A=sheet(S.surfaces[0]),C=sheet(S.surfaces[1]);
  for(const [j,q] of k.chart.entries()){const fa=foot(A,q),fc=foot(C,q);if(j%5===0||j===k.chart.length-1)console.log('(e) crease',S.node,'chart',j,'of',k.chart.length,'dA',fa.d.toExponential(2),'dC',fc.d.toExponential(2),fa.out||fc.out?'OUT':'');}});
