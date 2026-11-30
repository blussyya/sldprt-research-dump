// What the converter's own 78cfd94 row check sees, at dense u: the radial distance from its fitted
// spine and the across distance from Fit.contact of its fitted spine point (its code, its reference),
// next to the own exact measure from measure.js at the same u. Shows where the converter's
// reference slides with its fitted spine.
// usage: node convcheck.js <converter root> <part> <faceId> <fit.json> <meas.json>
'use strict';
const fs=require('fs');const [R,part,fid,fitp,measp]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const G=require(R+'/src/geom/eval'),Fit=require(R+'/src/brep/fit');
const f=N.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);
const FIT=JSON.parse(fs.readFileSync(fitp)),ME=JSON.parse(fs.readFileSync(measp)),sp=FIT.spine,[t0,t1]=FIT.uRange;
const S={type:'bspline',...FIT.surface,uClosed:false,vClosed:false};const cache=new Map();
const {sub,mul,dot,norm,unit,dist}=G;
const fmt=x=>x.toExponential(2);
for(const i of [0,1]){let worst={e:0},rows=[];
  for(const q of ME.rows[i]){const X=G.bsplineSurface(S,q.u,i).p;const t=Fit.nearestParam(sp,X,t0+(t1-t0)*q.u),C=G.curvePoint(sp,t);
    const rad=Math.abs(dist(X,C)-r),h=(t1-t0)*1e-5,P=Fit.contact(b,i,C,cache),Pa=Fit.contact(b,i,G.curvePoint(sp,t-h),cache),Pb=Fit.contact(b,i,G.curvePoint(sp,t+h),cache);
    const T=unit(sub(Pb,Pa)),w=sub(X,P),across=norm(sub(w,mul(T,dot(w,T)))),e=Math.max(rad,across);rows.push({u:q.u,e,rad,across,exact:q.d,ref:dist(P,X)});
    if(e>worst.e)worst={e,u:q.u,rad,across,exact:q.d};}
  console.log(`row v=${i}: converter's measure max ${fmt(worst.e)} (radial ${fmt(worst.rad)}, across ${fmt(worst.across)}) at u ${worst.u.toExponential(3)}, where the exact measure says ${fmt(worst.exact)}`);
  const big=rows.filter(q=>q.exact>1e-8);if(big.length){const m=big.reduce((x,y)=>y.exact>x.exact?y:x);
    console.log(`   at the worst exact point (u ${m.u.toExponential(3)}, exact ${fmt(m.exact)}) the converter's measure gives ${fmt(m.e)}; exact > 1e-8 at ${big.length} points, converter > 1e-8 at ${rows.filter(q=>q.e>1e-8).length}`);}
  const away=rows.filter(q=>q.u>0.01);console.log(`   u > 0.01: converter max ${fmt(Math.max(...away.map(q=>q.e)))}, exact max ${fmt(Math.max(...away.map(q=>q.exact)))}`);}
