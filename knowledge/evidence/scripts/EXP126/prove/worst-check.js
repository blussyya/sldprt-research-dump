// Claim 1: the worst radial sample radial-fast.js found on a fit, re-measured with the exact spine
// solver (grid-seeded, then from the section), and its nearest point on the fitted spine.
// usage: node worst-check.js <fit json> <u> <v>
'use strict';
const fs=require('fs'),F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2])),u=+process.argv[3],v=+process.argv[4];
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const b=N.faces.find(f=>f.id===J.face).surface,sp=b.spine,[OA,OB]=sp.surfaces,sg=O=>O.basis.sense===-1?-1:1;
const S=F.twoOffsetSpine(OA.basis,sg(OA)*OA.d,OB.basis,sg(OB)*OB.d,'bilinear');
const surf={du:J.surface.du,dv:J.surface.dv,ctrl:J.surface.ctrl,weights:J.surface.weights,ku:J.surface.ku,kv:J.surface.kv};
const X=F.ev(surf,u,v).p,[t0,t1]=J.uRange,t=t0+(t1-t0)*u;
const sec=S.at(F.curvePt(J.spine,t).p),q1=S.at(X,sec.x,'feet'),q0=S.at(X);
const m=F.curveNear(J.spine,X,null,t);
console.log(`${process.argv[2]} u ${u} v ${v}: exact pipe distance ${(F.dist(X,q1.c)-0.002).toExponential(3)} m (from the section, residual ${q1.res.toExponential(1)}), ${(F.dist(X,q0.c)-0.002).toExponential(3)} m (grid seeds, residual ${q0.res.toExponential(1)}); via the fitted spine ${(m.d-0.002).toExponential(3)} m`);
