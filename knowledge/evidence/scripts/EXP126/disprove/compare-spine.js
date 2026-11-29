// Converter's fitted spine (from fit-run.js JSON) against the exact spine, both ways, dense.
//   node compare-spine.js <fit.json> <faceId>
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const fid=+process.argv[3],b=L.face(fid).surface,sp=b.spine,fit=J.faces[fid];
const C=S.twoOffsetsOf(sp,'ab'),poly=S.polyline(C,sp.chart[0],sp.end.p,2e-5);
const near=P=>{let bi=0,bd=Infinity;poly.forEach((q,k)=>{const d=g.dist(q.c,P);if(d<bd){bd=d;bi=k;}});return bi;};
const c=fit.spine,[a,z]=g.curveRange(c);
// fitted -> exact over the fit's own range and over the face's part (uRange)
const M=3000,rows=[];
for(let i=0;i<=M;i++){const t=a+(z-a)*i/M,P=g.curveDers(c,t).p,k=near(P),n=X.nearest(C,P,poly[k]);rows.push({t,d:n.d,k,res:n.res});}
const inFace=r=>r.t>=fit.uRange[0]&&r.t<=fit.uRange[1];
const mx=rs=>rs.reduce((m,r)=>r.d>m.d?r:m,{d:-1});
const all=mx(rows),face=mx(rows.filter(inFace));
console.log('face',fid,'converter reported spine error',fit.spineError,'surface error',fit.error);
console.log(' fitted spine range',a,z,'face uRange',fit.uRange);
console.log(' fitted->exact: max',all.d.toExponential(3),'at t',all.t.toFixed(5),'(exact polyline index',all.k,'of',poly.length,') ; within the face range max',face.d.toExponential(3),'at t',face.t.toFixed(5));
const over=rows.filter(r=>r.d>1e-8);console.log(' samples over 1e-8:',over.length,'of',rows.length,over.length?('t from '+over[0].t.toFixed(5)+' to '+over[over.length-1].t.toFixed(5)):'');
// distance profile
for(const f of [0,0.001,0.002,0.005,0.01,0.02,0.05,0.1,0.2,0.5,0.8,0.9,0.95,0.98,0.99,1]){const r=rows[Math.round(f*M)];console.log('   t',r.t.toFixed(5),'d',r.d.toExponential(2),'exact idx',r.k);}
// exact -> fitted
let e2=0,e2at=null;for(const [k,q] of poly.entries()){const f=g.curveFoot(c,q.c);if(!f.end&&f.d>e2){e2=f.d;e2at=k;}}
console.log(' exact->fitted (exact points whose foot is inside the fitted range): max',e2.toExponential(3),'at exact index',e2at);
