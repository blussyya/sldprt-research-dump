// Claim 1, dense radial check: distance of the fitted patch to the pipe of radius r round a spine
// curve, with the spine taken as the converter's fitted spine. measure-face.js found that spine
// within 9.3e-10 m of my exact spine for t >= 0.0005 (and the same curve in both commits), so this
// reads the radial error to about 1e-9 m there; it is a cheap dense pass, not the reference.
// Nearest spine point: my own Newton (ref.curveNear) from the best of 81 samples within +-0.02 of
// the section's own parameter (Newton from the section's parameter alone failed on d5667a7's patch,
// whose points sit far from their own sections: worst-check.js).
// usage: node radial-fast.js <fit json> <n u> <n v>
'use strict';
const fs=require('fs'),F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2])),NU=+process.argv[3],NV=+process.argv[4];
const r=0.002,fsp=J.spine,[t0,t1]=J.uRange,fmt=x=>x.toExponential(2);
const surf={du:J.surface.du,dv:J.surface.dv,ctrl:J.surface.ctrl,weights:J.surface.weights,ku:J.surface.ku,kv:J.surface.kv};
let mx={d:0},over=0,n=0,skipped=0;const bands=new Map();
for(let i=0;i<=NU;i++){const u=i/NU,t=t0+(t1-t0)*u;if(t<0.0005){skipped++;continue;}
  for(let j=0;j<=NV;j++){const v=j/NV,X=F.ev(surf,u,v).p,m=F.curveNear(fsp,X,null,t,0.02),d=Math.abs(m.d-r);n++;if(d>1e-8)over++;
    if(d>mx.d)mx={d,u,v};const k=Math.floor(u*20)/20;bands.set(k,Math.max(bands.get(k)||0,d));}}
console.log(`${process.argv[2]}: ${n} samples (${NU+1} u x ${NV+1} v, t < 0.0005 left out: ${skipped} sections): max radial ${fmt(mx.d)} m at u ${mx.u.toFixed(5)} v ${mx.v.toFixed(3)}; ${over} samples over 1e-8 m`);
console.log('  max by u band of 0.05: '+[...bands.entries()].map(([k,d])=>`${k.toFixed(2)}:${fmt(d)}`).join(' '));
