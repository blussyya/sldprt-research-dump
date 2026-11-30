// Is the file's T point on the offsets' intersection? Solve the own ball system on planes through
// the T point, seeded from the converter's feet of the T point, and report the centre found; then
// the angle between the normals there and the distance to the marched exact spine.
// usage: node tbranch.js <converter root> <part> <faceId> <march.json>
const fs=require('fs');const [R,part,fid,marchp]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const Fit=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval');
const {dist,sub,mul,dot,norm,unit,cross,add}=require('./nurbs');const {sheet,blendSolver}=require('./exact');
const f=N.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;const T0=[sp.start,sp.end].find(x=>x&&x.type==='T').p;
const a=JSON.parse(fs.readFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/signs-${fid}.json`));
const Sv=blendSolver(b.surfaces,r,a);const M=JSON.parse(fs.readFileSync(marchp)).stations;
const x0=[];for(const i of [0,1]){const Fc=Fit.contact(b,i,T0,new Map()),g=G.surfaceInverse(b.surfaces[i],Fc),sh=sheet(b.surfaces[i]),e=sh.ev(g.u,g.v);
  const w=sub(T0,e.p);console.log(`support ${i}: converter foot of T at (${g.u.toFixed(6)}, ${g.v.toFixed(6)}): |T-F| - r ${(norm(w)-r).toExponential(3)}, sideways ${norm(sub(w,mul(e.n,dot(w,e.n)))).toExponential(2)}, (T-F).n - a ${(dot(w,e.n)-a[i]).toExponential(3)}`);x0.push(g.u,g.v);}
// residual of the ball system at the converter's feet
const st=Sv.state(x0);console.log('own system at the converter feet: |c0 - c1| =',dist(Sv.state([x0[0],x0[1],x0[2],x0[3]]).c,add(sheet(b.surfaces[1]).ev(x0[2],x0[3]).p,mul(sheet(b.surfaces[1]).ev(x0[2],x0[3]).n,a[1]))).toExponential(3),'centre from support 0 to T',dist(st.c,T0).toExponential(3));
for(const T of [[1,0,0],[0,1,0],[0,0,1]]){const B=Sv.ballSt(c=>dot(sub(c,T0),T),x0);const ang=Math.acos(Math.min(1,dot(B.n[0],B.n[1])));
  let md=Infinity;for(const m of M)md=Math.min(md,dist(m.c,B.c));
  console.log(`plane through T normal ${T}: res ${B.res.toExponential(1)}, |c - T| ${dist(B.c,T0).toExponential(3)}, normals angle ${ang.toExponential(3)}, to marched spine ${md.toExponential(3)}`);}
