// Generic version of measure-face-A2.js for any blend face on two B-surface supports whose spine is
// an intersection of their offsets. Takes fit-run.js JSON (faces[id].surface) or compare-trees.js
// JSON (out[id].surface). Stations are measured from the spine's first chart point.
//   node measure-face-A3.js <fit.json> <faceId> [nu] [nv]
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const fid=+process.argv[3],NU=+(process.argv[4]||100),NV=+(process.argv[5]||6);
const fit=(J.faces||J)[fid];if(!fit||!fit.surface){console.log('face',fid,'no fit',fit&&fit.failed);process.exit(0);}
const b=L.face(fid).surface,sp=b.spine.type==='trimmed'?b.spine.basis:b.spine,F=fit.surface,r=Math.abs(b.range[0]);
const C=S.twoOffsetsOf(sp,'ab'),ch=sp.chart;
const poly=S.polyline(C,ch[0],ch[ch.length-1],Math.min(2e-5,1e-3*g.dist(ch[0],ch[ch.length-1])));
const iA=b.surfaces.findIndex(q=>q===C.A.b||(q.type==='bspline'&&JSON.stringify(q.ctrl)===JSON.stringify(C.A.b.ctrl)));if(iA<0)throw Error('support mapping');
const contact=(st,i)=>i===iA?st.baseA:st.baseB;
const arc=[0];for(let i=1;i<poly.length;i++)arc.push(arc[i-1]+g.dist(poly[i].c,poly[i-1].c));
const sIdx=P=>{let bi=0,bd=Infinity;poly.forEach((q,k)=>{const d=g.dist(q.c,P);if(d<bd){bd=d;bi=k;}});return bi;};
const nearSpine=P=>{const k=sIdx(P),n=X.nearest(C,P,poly[k],q=>q.c,q=>C.tangent(q));n.k=k;return n;};
const station=n=>arc[n.k]+g.dot(g.sub(n.P,poly[n.k].c),C.tangent(poly[n.k]));
const f=L.face(fid),vs=[...new Set(f.loops.flatMap(l=>l.coedges.flatMap(co=>{const e=L.N.edges.get(co.edge);return e.v||[];})))];
const vst=vs.map(v=>station(nearSpine(L.N.vertices.get(v).p)));let lo=Math.min(...vst),hi=Math.max(...vst);
const stU=u=>station(nearSpine(g.evalS(F,u,0.5,'poly').p));
const dir=stU(1)>stU(0);
const uOf=s=>{let a=0,z=1;for(let k=0;k<45;k++){const m=(a+z)/2;if((stU(m)<s)===dir)a=m;else z=m;}return (a+z)/2;};
let ua=uOf(lo),uz=uOf(hi);if(ua>uz)[ua,uz]=[uz,ua];
let rad=0;for(let i=0;i<=NU;i++)for(let j=0;j<=NV;j++){const P=g.evalS(F,ua+(uz-ua)*i/NU,j/NV,'poly').p;rad=Math.max(rad,Math.abs(g.dist(P,nearSpine(P).P)-r));}
let row=0,rowOver=0;for(const v of [0,1])for(let i=0;i<=NU;i++){const P=g.evalS(F,ua+(uz-ua)*i/NU,v,'poly').p,ns=nearSpine(P),Q=[0,1].map(k=>contact(ns.state,k)),w=g.dist(P,Q[0])<=g.dist(P,Q[1])?0:1;
  const d=X.nearest(C,P,ns.state,q=>contact(q,w),null).d;row=Math.max(row,d);if(d>1e-8)rowOver++;}
function footF(P,u,v){for(let it=0;it<60;it++){const e=g.evalS(F,u,v,'poly'),w=g.sub(e.p,P),a=g.dot(e.su,e.su),bb=g.dot(e.su,e.sv),c=g.dot(e.sv,e.sv),x=g.dot(w,e.su),y=g.dot(w,e.sv),D=a*c-bb*bb;
  const nu=Math.min(1,Math.max(0,u-(c*x-bb*y)/D)),nv=Math.min(1,Math.max(0,v-(a*y-bb*x)/D));if(Math.abs(nu-u)<1e-15&&Math.abs(nv-v)<1e-15)break;u=nu;v=nv;}return g.dist(g.evalS(F,u,v,'poly').p,P);}
let ex=0,exOver=0;for(let i=0;i<=NU;i++){const u=ua+(uz-ua)*i/NU,ns=nearSpine(g.evalS(F,u,0.5,'poly').p);for(const k of [0,1]){const E=contact(ns.state,k),d=Math.min(footF(E,u,0),footF(E,u,1));ex=Math.max(ex,d);if(d>1e-8)exOver++;}}
console.log(require('path').basename(process.argv[2]),'face',fid,'stations',lo.toExponential(3)+'..'+hi.toExponential(3),'of',arc[arc.length-1].toExponential(3),'r',r,'reported',(fit.error||0).toExponential(2),'| radial',rad.toExponential(2),'| rows->contacts',row.toExponential(2),'('+rowOver+' of',2*(NU+1),'over) | contacts->surface',ex.toExponential(2),'('+exOver+' over) | face u',ua.toFixed(4)+'..'+uz.toFixed(4));
