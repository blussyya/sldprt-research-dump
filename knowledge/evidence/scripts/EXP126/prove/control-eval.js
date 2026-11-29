// Controls for ref.js before any measurement:
//  1. my B-spline evaluation vs the converter's (two independent codes), inside the knot range
//  2. my first derivatives and mixed derivative vs central differences of my own points
//  3. Parasolid vertices on B-surface faces: distance from my surface (nearOff with d = 0) against
//     the vertex's stored tolerance (1e-8 m bar when it has none)
// usage: node control-eval.js <converter root>
'use strict';
const R=process.argv[2]||'/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f';
const F=require('./ref'),G=require(R+'/src/geom/eval');
const N=F.load(R);
const surfs=new Map();for(const f of N.faces){const s=f.surface;const walk=x=>{if(!x||surfs.has(x.node+'/'+x.type))return;
  if(x.type==='bspline')surfs.set(x.node+'/'+x.type,x);if(x.basis)walk(x.basis);if(x.surfaces)x.surfaces.forEach(walk);if(x.spine&&x.spine.surfaces)x.spine.surfaces.forEach(walk);};walk(s);}
const want=[4589,4590,15909,15910,15506,15923,15500];
let rnd=12345;const rand=()=>{rnd=(rnd*1103515245+12345)%2147483648;return rnd/2147483648;};
for(const id of want){const s=surfs.get(id+'/bspline');if(!s){console.log('missing',id);continue;}
  const [u0,u1,v0,v1]=F.range(s);let dp=0,dd=0,fd=0,fm=0,scale=0;
  for(let k=0;k<300;k++){const u=u0+(u1-u0)*(0.02+0.96*rand()),v=v0+(v1-v0)*(0.02+0.96*rand());
    const a=F.ev(s,u,v),b=G.bsplineSurface(s,u,v);dp=Math.max(dp,F.dist(a.p,b.p));dd=Math.max(dd,F.dist(a.du,b.du)/F.norm(a.du),F.dist(a.dv,b.dv)/F.norm(a.dv));
    scale=Math.max(scale,F.norm(a.p));
    const hu=(u1-u0)*1e-6,hv=(v1-v0)*1e-6,D=F.dersIn(s,u,v);
    const su=F.mul(F.sub(F.dersIn(s,u+hu,v).S,F.dersIn(s,u-hu,v).S),1/(2*hu)),sv=F.mul(F.sub(F.dersIn(s,u,v+hv).S,F.dersIn(s,u,v-hv).S),1/(2*hv));
    const suv=F.mul(F.sub(F.dersIn(s,u+hu,v).Sv,F.dersIn(s,u-hu,v).Sv),1/(2*hu));
    fd=Math.max(fd,F.dist(su,D.Su)/F.norm(D.Su),F.dist(sv,D.Sv)/F.norm(D.Sv));fm=Math.max(fm,F.dist(suv,D.Suv)/(F.norm(D.Suv)+1e-30));}
  console.log(`surface ${id}: deg ${s.du}x${s.dv} rational ${!!s.weights} | mine vs converter: point ${dp.toExponential(2)} m, tangents ${dd.toExponential(2)} rel | my Su,Sv vs differences ${fd.toExponential(2)} rel, Suv ${fm.toExponential(2)} rel`);}
// 3. vertices of faces lying directly on these B-surfaces
for(const id of want){const faces=N.faces.filter(f=>f.surface.type==='bspline'&&f.surface.node===id);if(!faces.length)continue;
  const vs=new Set();for(const f of faces)for(const l of f.loops)for(const co of l.coedges){const e=N.edges.get(co.edge);if(e.v)e.v.forEach(x=>vs.add(x));}
  const s=faces[0].surface;let worst=0,over=0,rows=[];
  for(const vid of vs){const V=N.vertices.get(vid),r=F.nearOff(s,0,V.p,'bilinear',{pad:0.05,grid:30}),tol=V.tolerance||1e-8;
    rows.push([vid,r.d,tol,r.out]);if(r.d>tol)over++;worst=Math.max(worst,r.d/tol);}
  console.log(`faces on ${id}: ${faces.map(f=>f.id)} | ${vs.size} vertices, ${over} further than their tolerance; worst d/tol ${worst.toFixed(3)}`);
  for(const r of rows)console.log(`   vertex ${r[0]} d ${r[1].toExponential(2)} tol ${r[2].toExponential(2)} out ${r[3]}`);}
