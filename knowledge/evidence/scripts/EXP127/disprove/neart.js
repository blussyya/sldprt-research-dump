// Print the rows' errors next to the T end from a measure.js output, with three ways to say how far
// a point is from the T limit: |c - T| (exact centre to the file's T point), arc length along the
// exact spine to its T end (sT - s), and arc length along the converter's fitted spine from its start.
// usage: node neart.js <meas.json> <fit.json> [umax]
const fs=require('fs');const {curve,dist}=require('./nurbs');
const [mp,fp,umaxS]=process.argv.slice(2);const M=JSON.parse(fs.readFileSync(mp)),F=JSON.parse(fs.readFileSync(fp));
const umax=+(umaxS||0.01),[t0,t1]=F.uRange;
// arc length along the fitted spine from t0 to t0+(t1-t0)u
const arc=u=>{const n=2000;let L=0,P=curve(F.spine,t0).p;for(let k=1;k<=n;k++){const Q=curve(F.spine,t0+(t1-t0)*u*k/n).p;L+=dist(P,Q);P=Q;}return L;};
const e=x=>x===null||x===undefined?'-':x.toExponential(2);
console.log('u          arcFit    sT-s      |c-T|     row0 d   (inSurf,along,clamp)      row1 d   (inSurf,along,clamp)   spine d');
const r0=M.rows[0],r1=M.rows[1];
for(let k=0;k<r0.length;k++){const a=r0[k],b=r1[k];if(a.u>umax)break;const sp=M.spine.find(q=>q.u===a.u);
  console.log(a.u.toExponential(3).padEnd(11),e(arc(a.u)).padEnd(9),e(M.sT-a.s).padEnd(9),e(a.dT).padEnd(9),e(a.d).padEnd(8),`(${e(a.inSurf)},${e(a.along)},${a.clamped?'C':'-'})`.padEnd(26),e(b.d).padEnd(8),`(${e(b.inSurf)},${e(b.along)},${b.clamped?'C':'-'})`.padEnd(24),sp?e(sp.d)+' s '+e(M.sT-sp.s):'');}
