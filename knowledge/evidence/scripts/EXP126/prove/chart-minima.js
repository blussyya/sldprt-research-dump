// Claim 3 follow-up: every local nearest point of the parametric offset to each chart point of
// spine 5689 (face 2664), from a wide multistart, under both corner models. Lists distinct minima
// with their region (inside / past an edge / past a corner), so a foot past a corner is not missed.
// Cross-check: the converter's own surfaceEval of the offset (d5667a7 and ddbfd8f copies) at my feet.
'use strict';
const SCR='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/';
const F=require('./ref'),Gnew=require(SCR+'prove126-ddbfd8f/src/geom/eval'),Gold=require(SCR+'prove126-d5667a7/src/geom/eval');
const N=F.load(SCR+'prove126-ddbfd8f');
const fmt=x=>x.toExponential(2);
const b=N.faces.find(f=>f.id===2664).surface,sp=b.spine;
for(const O of sp.surfaces){const s=O.basis,[u0,u1,v0,v1]=F.range(s),d=O.d*(s.sense===-1?-1:1);
  console.log(`\noffset ${O.node} of ${s.node}: u[${u0},${u1}] v[${v0.toFixed(6)},${v1.toFixed(6)}]`);
  for(const [k,X] of sp.chart.entries()){
    for(const model of ['bilinear','plane']){
      const mins=[];
      for(let i=0;i<=24;i++)for(let j=0;j<=24;j++){const u=u0-4+(u1-u0+8)*i/24,v=v0-(v1-v0)+(3*(v1-v0))*j/24;
        const r=F.lm(x=>F.sub(F.off(s,d,x[0],x[1],model).p,X),[u,v],{h:[1e-7,(v1-v0)*1e-7]});
        if(r.res>1e-4)continue;
        if(!mins.some(m=>Math.abs(m.u-r.x[0])<1e-6&&Math.abs(m.v-r.x[1])<1e-6*(v1-v0)))mins.push({u:r.x[0],v:r.x[1],d:r.res,out:F.off(s,d,r.x[0],r.x[1],model).out});}
      mins.sort((a,b)=>a.d-b.d);
      console.log(`  chart${k} ${model.padEnd(8)}: ${mins.slice(0,4).map(m=>`u ${m.u.toFixed(5)} v ${m.v.toFixed(6)} [${['in','edge','corner'][m.out]}] ${fmt(m.d)}`).join(' | ')}`);
    }
    // converter evaluation at my best bilinear foot
    const r=F.nearOff(s,d,X,'bilinear',{pad:1});
    const on=Gnew.surfaceEval(O,r.u,r.v).p,oo=Gold.surfaceEval(O,r.u,r.v).p;
    console.log(`         converter surfaceEval(offset) at my foot: ddbfd8f ${fmt(F.dist(on,X))} m, d5667a7 ${fmt(F.dist(oo,X))} m`);
  }}
