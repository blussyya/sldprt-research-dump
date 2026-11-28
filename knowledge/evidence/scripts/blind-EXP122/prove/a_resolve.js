// Part A only: what the full converter path (procedural.resolve) reports for edge 152, main and seeded copy.
const fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const roots={main:'/home/user/solidworks-converters',seed:'/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed'};
for(const [name,R] of Object.entries(roots)){
  const S=require(R+'/src'),N=require(R+'/src/brep/native'),P=require(R+'/src/brep/procedural');
  const M=N.build(S.readBrep(fs.readFileSync(file)).parsed),t=Date.now(),X=P.resolve(M);
  const over=[...X.edges.values()].filter(e=>e.fit>1e-8).map(e=>[e.id,e.fit.toExponential(3)]);
  console.log(`[${name}] resolve ${Date.now()-t} ms  edge 152 fit ${X.edges.get(152).fit}  report.maxError ${X.report.maxError}  edges over 1e-8: ${JSON.stringify(over)}`);
}
