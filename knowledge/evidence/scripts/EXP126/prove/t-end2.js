// Claim 1, T end, second try: solve the exact spine through the fitted spine's points going
// backwards from t = 0.002 (where the solve converges) towards the T limit, each start the
// previous converged solution, so the solve is not pulled to the touching point. Also gives the
// lower bound max(dist to offset A, dist to offset B) for every sample, which needs no spine solve.
// usage: node t-end2.js <fit json>
'use strict';
const fs=require('fs');
const F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2]));
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const b=N.faces.find(f=>f.id===J.face).surface,sp=b.spine,[OA,OB]=sp.surfaces;
const sg=O=>O.basis.sense===-1?-1:1;
const S=F.twoOffsetSpine(OA.basis,sg(OA)*OA.d,OB.basis,sg(OB)*OB.d,'bilinear');
const fmt=x=>x.toExponential(2),fsp=J.spine,Tp=sp.start.p;
let x=S.at(F.curvePt(fsp,0.002).p).x,mx={d:0},mxL={d:0};
console.log(`face ${J.face} (${J.root.split('/').pop()})\n t          |X-T|     d spine    residual   lower bound max(dA,dB)`);
const seedA=[x[0],x[1]],seedB=[x[2],x[3]];
for(let k=400;k>=0;k--){const t=0.002*k/400,X=F.curvePt(fsp,t).p;
  let q=S.at(X,x,'direct');for(let i=0;i<5&&q.res>1e-16;i++){const q2=S.at(X,q.x,'direct');if(q2.res<q.res)q=q2;else break;}
  const conv=q.res<1e-15;if(conv)x=q.x;
  const dA=F.nearOff(OA.basis,sg(OA)*OA.d,X,'bilinear',{seed:{u:q.x[0],v:q.x[1]}}).d,dB=F.nearOff(OB.basis,sg(OB)*OB.d,X,'bilinear',{seed:{u:q.x[2],v:q.x[3]}}).d,lb=Math.max(dA,dB);
  const d=F.dist(X,q.c);if(conv&&d>mx.d)mx={d,t};if(lb>mxL.d)mxL={d:lb,t};
  if(k%20===0||(!conv&&k%4===0))console.log(` ${t.toFixed(6)}  ${fmt(F.dist(X,Tp))}  ${fmt(d)}  ${fmt(q.res)}${conv?'':' (not converged)'}  ${fmt(lb)}`);}
console.log(`converged samples: max distance to the exact spine ${fmt(mx.d)} m at t ${mx.t}; lower bound over all samples: max ${fmt(mxL.d)} m at t ${mxL.t}`);
