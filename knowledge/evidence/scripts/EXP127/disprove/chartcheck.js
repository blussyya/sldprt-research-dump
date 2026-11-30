// Every spine chart point and limit point against the own exact spine: ball solve on the plane
// through the point normal to the exact tangent, seeded from the nearest marched station.
// Distance 0 (to ~1e-15 m) means the own model (supports, offset sense, ruled extension past the
// knot range) reproduces Parasolid's own spine points there.
// usage: node chartcheck.js <converter root> <part> <faceId> <march.json>
const fs=require('fs');const [R,part,fid,marchp]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {dist,sub,add,mul,dot,cross,unit}=require('./nurbs');const {blendSolver}=require('./exact');
const f=N.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const a=JSON.parse(fs.readFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/signs-${fid}.json`));
const Sv=blendSolver(b.surfaces,r,a);const M=JSON.parse(fs.readFileSync(marchp)).stations;for(const m of M)m.n=Sv.state(m.x).n;
const pts=[...sp.chart.map((q,k)=>['chart'+k,q]),...[sp.start,sp.end].filter(Boolean).flatMap(L=>L.hvec.map((q,k)=>[L.type+'-limit hvec'+k,q]))];
for(const [name,q] of pts){let bd=Infinity,bk=0;M.forEach((m,k)=>{const d=dist(m.c,q);if(d<bd){bd=d;bk=k;}});
  let T=unit(cross(M[bk].n[0],M[bk].n[1]));const B=Sv.ballSt(c=>dot(sub(c,q),T),M[bk].x);
  console.log(name.padEnd(16),'|c - point|',dist(B.c,q).toExponential(3),'res',B.res.toExponential(1),'station s',M[bk].s.toExponential(6),'support params',B.x.map(v=>v.toFixed(4)).join(','),B.out?'(past a knot range)':'');}
