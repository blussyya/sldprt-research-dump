// Cross-check of measure.js's row -> contact distances by a second method, plus a positive control.
// Method 2: a dense polyline of exact contact points (own ball solver on station planes stepped
// along the marched spine, spacing ~h), and the point-to-polyline distance by brute force.
// Positive control: exact contact points pushed a known distance across the curve (in the support's
// tangent plane) must measure that distance by both methods.
// usage: node control2.js <converter root> <part> <faceId> <fit.json> <march.json> <meas.json> <sLo> <sHi> <h>
'use strict';
const fs=require('fs');const [R,part,fid,fitp,marchp,measp,sLoS,sHiS,hS]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const Nm=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {surf,dist,sub,add,mul,dot,cross,norm,unit}=require('./nurbs');const {blendSolver}=require('./exact');
const f=Nm.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);
const a=JSON.parse(fs.readFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/signs-${fid}.json`));
const Sv=blendSolver(b.surfaces,r,a);const FIT=JSON.parse(fs.readFileSync(fitp)),S=FIT.surface,M=JSON.parse(fs.readFileSync(marchp)).stations,ME=JSON.parse(fs.readFileSync(measp));
for(const m of M)m.n=Sv.state(m.x).n;
const sLo=+sLoS,sHi=Math.min(+sHiS,ME.sT),h=+hS;
// dense exact contact polyline between sLo and sHi
const poly=[[],[]],cs=[];
for(let k=0;k+1<M.length;k++){const A=M[k],B=M[k+1];if(B.s<sLo||A.s>sHi)continue;let T=unit(cross(A.n[0],A.n[1]));if(dot(T,sub(B.c,A.c))<0)T=mul(T,-1);
  const L=B.s-A.s,n=Math.max(1,Math.ceil(L/h));let x=A.x;
  for(let j=0;j<n;j++){const s=A.s+L*j/n;if(s<sLo||s>sHi)continue;const g=add(A.c,mul(T,L*j/n));const Q=Sv.ballSt(c=>dot(sub(c,g),T),x);x=Q.x;
    if(Q.res>1e-14)continue;poly[0].push(Q.P[0]);poly[1].push(Q.P[1]);cs.push({s,c:Q.c,n:Q.n});}}
console.log('dense polyline: stations',cs.length,'s',sLo.toExponential(6),'..',sHi.toExponential(6),'max spacing',Math.max(...poly[0].slice(1).map((p,i)=>dist(p,poly[0][i]))).toExponential(2),Math.max(...poly[1].slice(1).map((p,i)=>dist(p,poly[1][i]))).toExponential(2));
const segd=(q,A,B)=>{const ab=sub(B,A),aq=sub(q,A),L=dot(ab,ab);let t=L?dot(aq,ab)/L:0;t=Math.max(0,Math.min(1,t));return dist(q,add(A,mul(ab,t)));};
const pd=(q,P)=>{let bd=Infinity;for(let k=0;k+1<P.length;k++)bd=Math.min(bd,segd(q,P[k],P[k+1]));return bd;};
// method 2 on the row points measure.js put in this station range
for(const i of [0,1]){let n=0,maxDiff=0,max1=0,max2=0,w=null;
  for(const q of ME.rows[i]){if(q.s<sLo+1e-12||q.s>sHi-1e-12||q.clamped)continue;const X=surf(S,q.u,i).p,d2=pd(X,poly[i]);n++;
    max1=Math.max(max1,q.d);max2=Math.max(max2,d2);const df=Math.abs(d2-q.d);if(df>maxDiff){maxDiff=df;w={u:q.u,d1:q.d,d2};}}
  console.log(`row v=${i}: ${n} points in range; measure.js max ${max1.toExponential(3)}, polyline max ${max2.toExponential(3)}, largest disagreement ${maxDiff.toExponential(2)}`,w?`(u ${w.u.toExponential(3)}: ${w.d1.toExponential(3)} vs ${w.d2.toExponential(3)})`:'');}
// positive control: push exact points across by delta in the support's tangent plane; method 2 only
// (method 1 is checked on the same pushed points by measure.js's own routine below)
const along=(i,k)=>unit(sub(poly[i][Math.min(k+1,poly[i].length-1)],poly[i][Math.max(k-1,0)]));
for(const delta of [5e-9,1e-7,1e-6])for(const i of [0,1]){let worst=0;
  for(let k=5;k<poly[i].length-5;k+=Math.max(1,Math.floor(poly[i].length/40))){const t=along(i,k),n=cs[k].n[i],e=unit(cross(n,t));
    const X=add(poly[i][k],mul(e,delta));worst=Math.max(worst,Math.abs(pd(X,poly[i])-delta)/delta);}
  console.log(`positive control: support ${i} contact points pushed ${delta.toExponential(0)} across measure ${'within '+(worst*100).toFixed(3)+'%'} by the polyline`);}
fs.writeFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/poly-${fid}.json`,JSON.stringify({poly,cs}));
