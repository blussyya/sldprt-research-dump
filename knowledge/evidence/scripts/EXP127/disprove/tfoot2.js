// The converter's foot of the T point (Fit.contact) next to the own foot and the fitted row at u = 0:
// which one is the first section built on, and is each a true foot (p - F along the normal at F)?
// usage: node tfoot2.js <converter root> <part> <faceId> <fit.json> <march.json>
const fs=require('fs');const [R,part,fid,fitp,marchp]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const Fit=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval');
const {surf,dist,sub,mul,dot,norm,unit,cross,curve}=require('./nurbs');const {sheet,foot}=require('./exact');
const f=N.faces.find(x=>x.id===+fid),b=f.surface;let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;const T0=[sp.start,sp.end].find(x=>x&&x.type==='T').p;
const FIT=JSON.parse(fs.readFileSync(fitp)),S=FIT.surface,M=JSON.parse(fs.readFileSync(marchp)).stations;
let bk=0,bd=Infinity;M.forEach((m,k)=>{const d=dist(m.c,T0);if(d<bd){bd=d;bk=k;}});
const C0=curve(FIT.spine,FIT.uRange[0]).p;console.log('fitted spine at the fit start vs T point',dist(C0,T0).toExponential(3));
for(const i of [0,1]){const sh=sheet(b.surfaces[i]);
  const Fc=Fit.contact(b,i,T0,new Map());
  const lat=F=>{const e=foot(sh,F,null);/* params of F */return e;};
  // own foot seeded at the exact T-end station, and own foot seeded from the converter's foot
  const Fo=foot(sh,T0,M[bk].x.slice(2*i,2*i+2));
  const g=G.surfaceInverse(b.surfaces[i],Fc);const Fo2=foot(sh,T0,[g.u,g.v]);
  const X=surf(S,0,i).p;
  const latOf=(F,uv)=>{const e=sh.ev(uv[0],uv[1]);const w=sub(T0,e.p);return norm(sub(w,mul(e.n,dot(w,e.n))));};
  console.log(`support ${i}: converter foot to row u=0 ${dist(Fc,X).toExponential(3)}; own foot (seeded at exact T end) to row ${dist(Fo.p,X).toExponential(3)}, its sideways residual ${latOf(Fo.p,[Fo.u,Fo.v]).toExponential(2)}; own foot seeded from the converter's to the converter's ${dist(Fo2.p,Fc).toExponential(3)}, sideways ${latOf(Fo2.p,[Fo2.u,Fo2.v]).toExponential(2)}; |T-Fc| ${dist(T0,Fc).toExponential(6)} |T-Fo| ${dist(T0,Fo.p).toExponential(6)}`);}
