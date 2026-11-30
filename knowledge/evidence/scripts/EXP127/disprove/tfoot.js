// Cause test for the near-T row error: the fitted surface's first section is built on the fitted
// spine's first point, which is the file's T point. Its own feet on the supports (own foot finder),
// measured against the dense exact contact polyline near the T end (control2.js output), and
// against the fitted rows at u = 0.
// usage: node tfoot.js <converter root> <part> <faceId> <march.json> <poly.json> <fit.json>
const fs=require('fs');const [R,part,fid,marchp,polyp,fitp]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {surf,dist,sub,add,mul,dot}=require('./nurbs');const {sheet,foot}=require('./exact');
const f=N.faces.find(x=>x.id===+fid),b=f.surface;let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const T0=[sp.start,sp.end].find(x=>x&&x.type==='T').p;
const M=JSON.parse(fs.readFileSync(marchp)).stations,PL=JSON.parse(fs.readFileSync(polyp)),S=JSON.parse(fs.readFileSync(fitp)).surface;
let bk=0,bd=Infinity;M.forEach((m,k)=>{const d=dist(m.c,T0);if(d<bd){bd=d;bk=k;}});
const segd=(q,A,B)=>{const ab=sub(B,A),aq=sub(q,A),L=dot(ab,ab);let t=L?dot(aq,ab)/L:0;t=Math.max(0,Math.min(1,t));return dist(q,add(A,mul(ab,t)));};
const pd=(q,P)=>{let bd=Infinity;for(let k=0;k+1<P.length;k++)bd=Math.min(bd,segd(q,P[k],P[k+1]));return bd;};
for(const i of [0,1]){const sh=sheet(b.surfaces[i]);const x=M[bk].x.slice(2*i,2*i+2);const F=foot(sh,T0,x);
  const X=surf(S,0,i).p;
  console.log(`support ${i}: foot of the T point is ${(F.d).toExponential(4)} from it (r - that = ${(0.002-Math.abs(F.d)).toExponential(3)}); foot to exact contact curve ${pd(F.p,PL.poly[i]).toExponential(3)}; foot to fitted row at u=0 ${dist(F.p,X).toExponential(3)}; fitted row u=0 to exact contact ${pd(X,PL.poly[i]).toExponential(3)}`);}
