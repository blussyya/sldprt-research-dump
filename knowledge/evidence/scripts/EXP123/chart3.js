// EXP-123 (NQ-077): spine chart point 3 of face 13194's blend. Feet on each offset at full
// precision, unseeded and seeded from its neighbours' feet; the bases' SURFACE_DATA (original and
// extended ranges), found by their original ranges.
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const P=S.readBrep(fs.readFileSync(process.argv[2])).parsed,M=N.build(P),f=M.faces.find(x=>x.id===+process.argv[3]),b=f.surface;
const c=b.spine.type==='trimmed'?b.spine.basis:b.spine,k=+(process.argv[4]||2);
for(const [name,O] of [['A',c.surfaces[0]],['B',c.surfaces[1]]]){
  const feet=c.chart.map((q,i)=>{const r=G.surfaceInverse(O,q);return {i,u:r.u,v:r.v,d:G.dist(G.surfaceEval(O,r.u,r.v).p,q)};});
  for(const r of feet)console.log(`${name} chart ${r.i}: foot (${r.u}, ${r.v}) distance ${r.d.toExponential(3)}`);
  for(const s of [feet[k-1],feet[k+1]]){const r=G.surfaceInverse(O,c.chart[k],{u:s.u,v:s.v});console.log(`${name} chart ${k} seeded from ${s.i}: (${r.u}, ${r.v}) distance ${G.dist(G.surfaceEval(O,r.u,r.v).p,c.chart[k]).toExponential(3)}`);}
  const B=O.basis,o=[B.ku[B.du],B.ku[B.ctrl.length]],w=[B.kv[B.dv],B.kv[B.ctrl[0].length]];
  const sd=[...P.nodes.values?P.nodes.values():Object.values(P.nodes)].filter(n=>n&&n.name==='SURFACE_DATA'&&Math.abs(n.values.original_vint[0]-w[0])<1e-12&&Math.abs(n.values.original_vint[1]-w[1])<1e-12);
  for(const n of sd)console.log(`${name} basis SURFACE_DATA: original u ${JSON.stringify(n.values.original_uint)} v ${JSON.stringify(n.values.original_vint)}, extended u ${JSON.stringify(n.values.extended_uint)} v ${JSON.stringify(n.values.extended_vint)}`);}
// the chart point against its neighbours
console.log('chart spacing: '+c.chart.slice(1).map((q,i)=>G.dist(q,c.chart[i]).toExponential(2)).join(', '));
