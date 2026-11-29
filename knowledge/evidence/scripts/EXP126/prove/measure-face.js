// Claim 1: measure a converter's fitted blend surface and fitted spine (fit-face.js output) against
// my own exact rolling-ball geometry: the spine solved as OA = OB on the two parametric offsets
// (ref.twoOffsetSpine), the blend as the pipe of radius r round it, between the contacts.
// Both directions: fitted -> exact (radial distance to the pipe, and how far past the contact arc),
// and exact -> fitted (exact section points, contacts included, to the fitted patch).
// usage: node measure-face.js <fit json> [corner model: bilinear|plane]
'use strict';
const fs=require('fs');
const F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2])),model=process.argv[3]||'bilinear';
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const face=N.faces.find(f=>f.id===J.face),b=face.surface,r=Math.abs(b.range[0]),sp=b.spine;
const fmt=x=>x.toExponential(2);
// signs of the offsets along the natural normals, from chart point 3
const sign=O=>{const s=O.basis;return [1,-1].map(g=>({g,d:F.nearOff(s,g*O.d,sp.chart[3],model,{pad:1}).d})).sort((a,b)=>a.d-b.d)[0].g;};
const [OA,OB]=sp.surfaces,gA=sign(OA),gB=sign(OB);
const S=F.twoOffsetSpine(OA.basis,gA*OA.d,OB.basis,gB*OB.d,model);
const supOf=i=>b.surfaces[i].node===OA.basis.node?'A':b.surfaces[i].node===OB.basis.node?'B':null;
const sup0=supOf(0),sup1=supOf(1);
const P0of=q=>sup0==='A'?q.qA:q.qB,P1of=q=>sup0==='A'?q.qB:q.qA;
console.log(`face ${J.face} (${J.root.split('/').pop()}), corner model ${model}: r ${r}, offsets ${OA.node} (sign ${gA}) and ${OB.node} (sign ${gB}); support 0 = ${sup0}, support 1 = ${sup1}`);
console.log(`converter reported: surface error ${fmt(J.error)}, spine error ${fmt(J.spineError)}, uRange ${J.uRange.map(x=>x.toFixed(6))}`);
const surf={du:J.surface.du,dv:J.surface.dv,ctrl:J.surface.ctrl,weights:J.surface.weights,ku:J.surface.ku,kv:J.surface.kv};
const fsp=J.spine,[lo,hi]=F.curveRange(fsp),[t0,t1]=J.uRange;

// ---- controls ----
let cc=0;for(const X of sp.chart){const q=S.at(X);cc=Math.max(cc,F.dist(q.c,X));}
console.log(`control: exact spine solved through each of the ${sp.chart.length} chart points lands on it within ${fmt(cc)} m`);
{let z=0,o=0,sh=0,cz=0,c1=0,ns=0;const X0=sp.chart[2],q=S.at(X0);
  const e1=F.unit(F.sub(q.qA,q.c)),e2=F.cross(q.T,e1);
  for(let k=0;k<12;k++){const th=k*Math.PI/6,dir=F.add(F.mul(e1,Math.cos(th)),F.mul(e2,Math.sin(th)));
    const X=F.add(q.c,F.mul(dir,r)),m=S.at(X,q.x,'direct');z=Math.max(z,Math.abs(F.dist(X,m.c)-r));
    const Y=F.add(q.c,F.mul(dir,r+1e-7)),n=S.at(Y,q.x,'direct');o=Math.max(o,Math.abs(F.dist(Y,n.c)-r-1e-7));
    const Z=F.add(q.c,F.mul(dir,5e-8)),w=S.at(Z,q.x,'direct');sh=Math.max(sh,Math.abs(F.dist(Z,w.c)-5e-8));}
  console.log(`control: 12 points built exactly r from the exact spine read |d| <= ${fmt(z)} m; built r + 1e-7 read 1e-7 within ${fmt(o)} m; built 5e-8 off the spine read 5e-8 within ${fmt(sh)} m`);
  // contact-curve distance: the contact itself (0) and 1e-7 along the support normal (1e-7)
  for(const side of ['A','B']){const P=side==='A'?q.qA:q.qB,n=F.unit(F.sub(q.c,P));
    cz=Math.max(cz,F.contactCurveDist(S,P,q.x,side).d);c1=Math.max(c1,Math.abs(F.contactCurveDist(S,F.add(P,F.mul(n,1e-7)),q.x,side).d-1e-7));}
  // clamped projection onto the fitted patch: a point 1e-7 off it along its normal
  for(const [u,v] of [[0.3,0.4],[0.7,0],[0.5,1]]){const D=F.dersIn(surf,u,v),n=F.unit(F.cross(D.Su,D.Sv)),Y=F.add(D.S,F.mul(n,1e-7));ns=Math.max(ns,Math.abs(F.nearSurf(surf,Y,{u:u+0.01,v:Math.min(1,Math.max(0,v-0.01))}).d-1e-7));}
  console.log(`control: contact-curve distance of the exact contacts at chart2 ${fmt(cz)} m, of points built 1e-7 off them along the normal: 1e-7 within ${fmt(c1)} m; patch projection of points built 1e-7 off the fitted patch: 1e-7 within ${fmt(ns)} m`);}

// ---- 1. the converter's fitted spine against the exact spine ----
{let prev=null,mx={d:0},mxF={d:0},over=0,n=0,maxRes=0;const rows=[];
  const ts=[];for(let k=0;k<=4000;k++)ts.push(lo+(hi-lo)*k/4000);for(let k=1;k<2000;k++)ts.push(lo+(hi-lo)*0.03*k/2000);ts.sort((a,b)=>a-b);
  for(const t of ts){const X=F.curvePt(fsp,t).p,q=S.at(X,prev,'feet');prev=q.x;const d=F.dist(X,q.c);n++;maxRes=Math.max(maxRes,q.res);
    if(d>1e-8)over++;if(d>mx.d)mx={d,t,res:q.res};if(t>=t0&&t<=t1&&d>mxF.d)mxF={d,t};rows.push({t,d});}
  console.log(`\n1. fitted spine vs exact spine: ${n} samples over [${lo},${hi}] (2000 extra in the first 3%): max ${fmt(mx.d)} m at t ${mx.t.toFixed(5)} (solver residual there ${fmt(mx.res)}); over the face's [${t0.toFixed(4)},${t1.toFixed(4)}] max ${fmt(mxF.d)} m at t ${mxF.t.toFixed(5)}; ${over} samples over 1e-8 m; worst solver residual ${fmt(maxRes)}`);
  const bands=[[0,0.001],[0.001,0.01],[0.01,0.03],[0.03,0.2],[0.2,0.5],[0.5,0.724],[0.724,0.9],[0.9,1]];
  console.log('   max by t band: '+bands.map(([a,z])=>`[${a},${z}] ${fmt(Math.max(0,...rows.filter(x=>x.t>=a&&x.t<=z).map(x=>x.d)))}`).join('  '));}

// ---- 2. fitted patch -> exact blend ----
const NU=800,VS=[...Array(21)].map((_,j)=>j/20);
let worst={d:0},arc={d:0},both={d:0},sec=null,maxRes=0;const rows=[];
for(let i=0;i<=NU;i++){const u=i/NU,t=t0+(t1-t0)*u,Xs=F.curvePt(fsp,t).p;sec=S.at(Xs,sec&&sec.x,'feet');
  let rowMax=0;
  for(const v of VS){const X=F.ev(surf,u,v).p,q=S.at(X,sec.x,'direct');maxRes=Math.max(maxRes,q.res);
    const d=F.dist(X,q.c)-r;rowMax=Math.max(rowMax,Math.abs(d));if(Math.abs(d)>worst.d)worst={d:Math.abs(d),u,v,signed:d};
    const a0=F.unit(F.sub(P0of(q),q.c)),a1=F.unit(F.sub(P1of(q),q.c)),x=F.unit(F.sub(X,q.c));
    const th=Math.acos(Math.min(1,F.dot(a0,a1))),f0=Math.acos(Math.min(1,F.dot(a0,x))),f1=Math.acos(Math.min(1,F.dot(a1,x)));
    const past=Math.max(0,(f0+f1-th)/2)*r;   // arc length beyond the nearer contact
    if(past>arc.d)arc={d:past,u,v};const tot=Math.hypot(d,past);if(tot>both.d)both={d:tot,u,v};}
  rows.push({u,t,surf:rowMax,spine:F.dist(Xs,sec.c)});}
console.log(`\n2. fitted patch -> exact pipe (${NU+1} x ${VS.length} samples): max radial |d| ${fmt(worst.d)} m (signed ${fmt(worst.signed)}) at u ${worst.u.toFixed(4)} v ${worst.v}; sections over 1e-8 m: ${rows.filter(x=>x.surf>1e-8).length} of ${rows.length}; worst solver residual ${fmt(maxRes)}`);
console.log(`   furthest past the contact-to-contact arc: ${fmt(arc.d)} m of arc at u ${arc.u} v ${arc.v}; radial and past-arc together: max ${fmt(both.d)} m at u ${both.u} v ${both.v}`);
let dmax=0;for(const x of rows)dmax=Math.max(dmax,Math.abs(x.surf-x.spine));
console.log(`   section by section |surface error - fitted spine error at that t|: max ${fmt(dmax)} m`);
const top=rows.slice().sort((a,b)=>b.surf-a.surf).slice(0,6);console.log('   worst sections (surface / fitted spine there): '+top.map(x=>`u ${x.u.toFixed(4)}: ${fmt(x.surf)} / ${fmt(x.spine)}`).join('; '));
// boundary rows to the exact contact curves (true curve distance)
{const out={0:{d:0},1:{d:0}};let sec2=null;
  for(let i=0;i<=200;i++){const u=i/200,t=t0+(t1-t0)*u,Xs=F.curvePt(fsp,t).p;sec2=S.at(Xs,sec2&&sec2.x,'feet');
    for(const v of [0,1]){const X=F.ev(surf,u,v).p,side=v===0?sup0:sup1,m=F.contactCurveDist(S,X,sec2.x,side);if(m.d>out[v].d)out[v]={d:m.d,u};}}
  console.log(`   boundary row v=0 to support-0's exact contact curve: max ${fmt(out[0].d)} m at u ${out[0].u}; v=1 to support 1's: ${fmt(out[1].d)} m at u ${out[1].u}`);}

// ---- 3. exact blend -> fitted patch ----
{let mx={d:0},mxC={d:0},sec3=null;const PH=[0,0.05,0.25,0.5,0.75,0.95,1];
  for(let i=0;i<=400;i++){const u=i/400,t=t0+(t1-t0)*u,Xs=F.curvePt(fsp,t).p;sec3=S.at(Xs,sec3&&sec3.x,'feet');
    const c=sec3.c,a0=F.sub(P0of(sec3),c),a1=F.sub(P1of(sec3),c),th=Math.acos(Math.min(1,F.dot(F.unit(a0),F.unit(a1))));
    const e0=F.unit(a0),e1=F.unit(F.sub(a1,F.mul(e0,F.dot(a1,e0))));
    for(const ph of PH){const Y=th<1e-12?P0of(sec3):F.add(c,F.mul(F.add(F.mul(e0,Math.cos(ph*th)),F.mul(e1,Math.sin(ph*th))),r));
      const m=F.nearSurf(surf,Y,{u,v:ph});if(m.d>mx.d)mx={d:m.d,u,ph};if((ph===0||ph===1)&&m.d>mxC.d)mxC={d:m.d,u,ph};}}
  console.log(`\n3. exact blend -> fitted patch (401 exact sections x 7 arc points, contacts included): max ${fmt(mx.d)} m at u ${mx.u} arc fraction ${mx.ph}; exact contacts alone: max ${fmt(mxC.d)} m at u ${mxC.u} (${mxC.ph?'support 1':'support 0'})`);}

// ---- 4. the converter's own contact points (fit-face.js) against true feet ----
{const cw={0:{lat:0,rad:0,gap:0},1:{lat:0,rad:0,gap:0}};
  for(const k of J.contacts){const q=S.at(k.c);
    for(const i of [0,1]){const p=i?k.p1:k.p0;if(!p)continue;const sup=b.surfaces[i],side=supOf(i),seed=side==='A'?{u:q.x[0],v:q.x[1]}:{u:q.x[2],v:q.x[3]};
      const m=F.nearOff(sup,0,p,model,{seed}),e=F.ev(sup,m.u,m.v,model),n=F.unit(F.cross(e.du,e.dv)),w=F.sub(k.c,p),lat=F.norm(F.sub(w,F.mul(n,F.dot(w,n))));
      const mine=F.nearOff(sup,0,k.c,model,{seed}),myFoot=F.ev(sup,mine.u,mine.v,model).p;
      cw[i].lat=Math.max(cw[i].lat,lat);cw[i].rad=Math.max(cw[i].rad,Math.abs(F.norm(w)-r));cw[i].gap=Math.max(cw[i].gap,F.dist(p,myFoot));}}
  for(const i of [0,1])console.log(`4. converter contact(b, ${i}) at ${J.contacts.length} of its spine points: furthest from my foot of the same point ${fmt(cw[i].gap)} m; c - p off the support normal by up to ${fmt(cw[i].lat)} m; |c - p| - r up to ${fmt(cw[i].rad)} m`);}
