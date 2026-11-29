// Claim 1, T end: map the two offsets' intersection next to Parasolid's T limit point. On offset A
// round the T point's foot, g = signed distance of OA(u, v) to offset B along B's normal; its zero
// set is the intersection seen from A. Prints the sign pattern on a grid of +-W metres in a frame at
// T (e1 along the fitted spine's start tangent, e2 across), and where the fitted spine and my
// backward-traced exact spine (t-end2.js) cross the grid.
// usage: node t-map.js <fit json> [half-width m]
'use strict';
const fs=require('fs');
const F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2])),W=+(process.argv[3]||4e-6);
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const b=N.faces.find(f=>f.id===J.face).surface,sp=b.spine,[OA,OB]=sp.surfaces;
const sg=O=>O.basis.sense===-1?-1:1,dA=sg(OA)*OA.d,dB=sg(OB)*OB.d;
const T=sp.start.p,fsp=J.spine;
const fa=F.nearOff(OA.basis,dA,T,'bilinear',{pad:1}),fb=F.nearOff(OB.basis,dB,T,'bilinear',{pad:1});
const eA=F.off(OA.basis,dA,fa.u,fa.v),n=eA.n,tan=F.curvePt(fsp,1e-4).p;
const e1=F.unit(F.sub(F.sub(tan,T),F.mul(n,F.dot(F.sub(tan,T),n)))),e2=F.cross(n,e1);
console.log(`face ${J.face}: T point ${fa.d.toExponential(2)} m from offset A, ${fb.d.toExponential(2)} from B; normals at the feet ${Math.acos(Math.min(1,F.dot(eA.n,F.off(OB.basis,dB,fb.u,fb.v).n))).toExponential(2)} rad apart`);
// point of A over (x, y) of the frame: solve OA(u,v) - T projected onto e1, e2 = (x, y)
let seed=[fa.u,fa.v];
const onA=(x,y)=>{const r=F.lm(z=>{const p=F.sub(F.off(OA.basis,dA,z[0],z[1]).p,T);return [F.dot(p,e1)-x,F.dot(p,e2)-y];},seed,{h:[1e-9,1e-9]});return r.x;};
let bseed={u:fb.u,v:fb.v};
const g=(x,y)=>{const z=onA(x,y),P=F.off(OA.basis,dA,z[0],z[1]).p,m=F.nearOff(OB.basis,dB,P,'bilinear',{seed:bseed}),Q=F.off(OB.basis,dB,m.u,m.v);
  return Math.sign(F.dot(F.sub(P,Q.p),Q.n))*m.d;};
const K=16,rows=[];let gmin=Infinity,gmax=-Infinity;
for(let j=K;j>=-K;j--){let line='';for(let i=-K;i<=K;i++){const v=g(W*i/K,W*j/K);gmin=Math.min(gmin,v);gmax=Math.max(gmax,v);line+=v>0?'+':v<0?'-':'0';}rows.push(line);}
// mark the fitted spine's crossings
const mark=(pts,ch)=>{for(const P of pts){const q=F.sub(P,T),x=F.dot(q,e1),y=F.dot(q,e2),i=Math.round(x/W*K)+K,j=K-Math.round(y/W*K);if(i>=0&&i<=2*K&&j>=0&&j<=2*K)rows[j]=rows[j].slice(0,i)+ch+rows[j].slice(i+1);}};
const fitPts=[];for(let k=0;k<=400;k++)fitPts.push(F.curvePt(fsp,0.003*k/400).p);mark(fitPts,'F');
// exact spine traced backwards (as t-end2.js)
const S=F.twoOffsetSpine(OA.basis,dA,OB.basis,dB,'bilinear');let x=S.at(F.curvePt(fsp,0.002).p).x;const ex=[];
for(let k=400;k>=0;k--){const X=F.curvePt(fsp,0.002*k/400).p,q=S.at(X,x,'direct');if(q.res<1e-15){x=q.x;ex.push(q.c);}}mark(ex,'E');mark([T],'T');
console.log(`g = signed distance A -> B, over +-${W} m (e1 right, e2 up), range ${gmin.toExponential(2)} .. ${gmax.toExponential(2)} m; F fitted spine (t <= 0.003), E traced exact spine, T the limit point`);
for(const l of rows)console.log('  '+l);
