// EXP-123 (NQ-077): at spine points of a blend, the converter's contact on each support against the
// foot of the spine's own offset: the spine point lies on offset i of basis i at some (u, v), so
// basis_i(u, v) is exactly d away along the normal. Are the supports those bases, and which foot is nearer?
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),f=M.faces.find(x=>x.id===+process.argv[3]),b=f.surface,x=v=>v.toExponential(3);
const c=b.spine.type==='trimmed'?b.spine.basis:b.spine,sp=F.spineOf(b,1e-8).curve,r=Math.abs(b.range[0]);
const nm=s=>s.type+(s.node||'')+(s.type==='offset'?'('+nm(s.basis)+')':'');
console.log(`supports: ${b.surfaces.map(nm).join(', ')}; senses ${JSON.stringify(b.senses)}; spine on ${c.surfaces.map(nm).join(', ')}`);
console.log(`same objects: support 0 is offset 0's basis ${b.surfaces[0]===c.surfaces[0].basis}, support 1 is offset 1's basis ${b.surfaces[1]===c.surfaces[1].basis}; support 0 is offset 1's basis ${b.surfaces[0]===c.surfaces[1].basis}`);
const near=[null,null];
for(const t of (process.argv[4]||'0.1,0.25,0.3,0.35,0.4,0.45,0.6').split(',').map(Number)){const p=G.curvePoint(sp,t);
  const out=[0,1].map(i=>{const P=F.contact(b,i,p,new Map()),O=c.surfaces.find(o=>o.basis===b.surfaces[i])||c.surfaces[i],q=G.surfaceInverse(O,p,near[i]);near[i]=q;
    const onO=G.dist(G.surfaceEval(O,q.u,q.v).p,p),Q=G.surfaceEval(O.basis,q.u,q.v).p;
    return `support ${i}: contact at ${x(G.dist(P,p))}, normal foot at ${x(G.dist(Q,p))} (spine ${x(onO)} off the offset, foot (${q.u.toFixed(4)}, ${q.v.toFixed(4)})), feet ${x(G.dist(P,Q))} apart`;});
  console.log(`t ${t}: ${out.join('; ')}`);}
