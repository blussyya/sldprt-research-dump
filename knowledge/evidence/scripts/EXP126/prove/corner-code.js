// Claim 3, first part: what each converter copy evaluates past a corner of a B-surface's knot
// range, against my two corner models, and past an edge. Also repeats the multistart foot search
// of chart-minima.js for face 13194's spine (the mirror of 2664's).
'use strict';
const SCR='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/';
const F=require('./ref'),Gnew=require(SCR+'prove126-ddbfd8f/src/geom/eval'),Gold=require(SCR+'prove126-d5667a7/src/geom/eval');
const N=F.load(SCR+'prove126-ddbfd8f');
const fmt=x=>x.toExponential(2);
const s=N.faces.find(f=>f.id===2664).surface.surfaces[1];   // bspline 4589
const [u0,u1,v0,v1]=F.range(s);
for(const [a,b] of [[-0.3,-0.01],[-2,-0.02],[1.5,0.05],[-1,0],[0,-0.05]]){
  const u=a<0?u0+a:a>0?u1+(a-0):u0+0.3,v=b<0?v0+b:b>0?v1+b:v0+0.05;
  const uu=a===0?u0+0.3:u,vv=b===0?v0+0.05:v;
  const B=F.ev(s,uu,vv,'bilinear'),P=F.ev(s,uu,vv,'plane'),n=Gnew.bsplineSurface(s,uu,vv),o=Gold.bsplineSurface(s,uu,vv);
  console.log(`(u,v)=(${uu.toFixed(3)},${vv.toFixed(4)}) [${['in','edge','corner'][B.out]}] ddbfd8f vs bilinear ${fmt(F.dist(n.p,B.p))} m (tangents ${fmt(Math.max(F.dist(n.du,B.du),F.dist(n.dv,B.dv)))}), vs plane ${fmt(F.dist(n.p,P.p))} | d5667a7 vs bilinear ${fmt(F.dist(o.p,B.p))}, vs plane ${fmt(F.dist(o.p,P.p))} (tangents ${fmt(Math.max(F.dist(o.du,P.du),F.dist(o.dv,P.dv)))})`);}
const b=N.faces.find(f=>f.id===13194).surface,sp=b.spine;
for(const O of sp.surfaces){const S=O.basis,[a0,a1,b0,b1]=F.range(S),d=O.d*(S.sense===-1?-1:1);
  console.log(`\nface 13194 spine ${sp.node}: offset ${O.node} of ${S.node}`);
  for(const [k,X] of sp.chart.entries())for(const model of ['bilinear','plane']){const mins=[];
    for(let i=0;i<=24;i++)for(let j=0;j<=24;j++){const u=a0-4+(a1-a0+8)*i/24,v=b0-(b1-b0)+(3*(b1-b0))*j/24;
      const r=F.lm(x=>F.sub(F.off(S,d,x[0],x[1],model).p,X),[u,v],{h:[1e-7,(b1-b0)*1e-7]});if(r.res>1e-4)continue;
      if(!mins.some(m=>Math.abs(m.u-r.x[0])<1e-6&&Math.abs(m.v-r.x[1])<1e-6*(b1-b0)))mins.push({u:r.x[0],v:r.x[1],d:r.res,out:F.off(S,d,r.x[0],r.x[1],model).out});}
    mins.sort((p,q)=>p.d-q.d);
    console.log(`  chart${k} ${model.padEnd(8)}: ${mins.slice(0,3).map(m=>`u ${m.u.toFixed(5)} v ${m.v.toFixed(6)} [${['in','edge','corner'][m.out]}] ${fmt(m.d)}`).join(' | ')}`);}}
