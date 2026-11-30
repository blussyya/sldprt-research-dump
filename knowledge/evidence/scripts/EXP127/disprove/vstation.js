// Where a vertex sits along the exact contact curves: its nearest point on each, from a dense
// polyline (control2.js output), and that point's station s.
// usage: node vstation.js <converter root> <part> <vertexId> <poly.json>
const fs=require('fs');const [R,part,vid,polyp]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const N=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {dist,sub,add,mul,dot}=require('./nurbs');const PL=JSON.parse(fs.readFileSync(polyp));const p=N.vertices.get(+vid).p;
for(const i of [0,1]){let bd=Infinity,bs=0;const P=PL.poly[i];
  for(let k=0;k+1<P.length;k++){const ab=sub(P[k+1],P[k]),L=dot(ab,ab);let t=L?dot(sub(p,P[k]),ab)/L:0;t=Math.max(0,Math.min(1,t));const d=dist(p,add(P[k],mul(ab,t)));if(d<bd){bd=d;bs=PL.cs[k].s+(PL.cs[k+1].s-PL.cs[k].s)*t;}}
  console.log(`vertex ${vid} to exact contact ${i}: ${bd.toExponential(4)} m, at station s ${bs.toExponential(8)}`);}
