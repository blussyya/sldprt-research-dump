// EXP-122, after the blind disprove agent: does keeping the seeded foot when it's within the end's
// tolerance (conv-tie) pick a different foot from keeping the nearer one (conv-seed)? Every trimmed
// SP_CURVE on an edge's curve or fins with two distinct vertices, not on a blend (their 2D curves are
// in Parasolid's blend (u, v)); both ends, seeded as spcurveEdge seeds them. Prints each end where the
// two rules' parameters differ by more than 1e-12, and the counts.
const fs=require('fs'),path=require('path'),[A,B]=[process.env.SEED,process.env.TIE];
const load=R=>({S:require(R+'/src'),N:require(R+'/src/brep/native'),G:require(R+'/src/geom/eval')});
const a=load(A),b=load(B),blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
let ends=0,diff=0;
for(const file of process.argv.slice(2)){let M;try{M=a.N.build(a.S.readBrep(fs.readFileSync(file)).parsed);}catch(err){continue;}
  for(const e of M.edges.values()){if(!e.v||e.v.length<2||e.v[0]===e.v[1])continue;
    const P=e.v.map(v=>M.vertices.get(v)),cs=[e.curve,...(e.pcurves||[]).map(pc=>pc.curve)].filter(k=>k&&k.type==='trimmed'&&k.basis.type==='spcurve'&&!blendish(k.basis.surface));
    for(const k of cs){const c=k.basis;let pa,pb;try{pa=a.G.curvePoint(c,k.t0);pb=a.G.curvePoint(c,k.t1);}catch(err){continue;}
      const d=(x,y)=>a.G.dist(x,y),sw=d(pa,P[0].p)+d(pb,P[1].p)>d(pa,P[1].p)+d(pb,P[0].p),seed=sw?[k.t1,k.t0]:[k.t0,k.t1];
      for(let i=0;i<2;i++){ends++;const keep=Math.max(1e-8,e.tolerance||0,P[i].tolerance||0);
        const r1=a.G.curveProject(c,P[i].p,seed[i]),r2=b.G.curveProject(c,P[i].p,seed[i],keep);
        if(Math.abs(r1.t-r2.t)>1e-12){diff++;console.log(JSON.stringify({part:path.basename(file).slice(0,36),edge:e.id,end:i,surface:c.surface.type,closed:!!(c.c2.closed),trim:seed[i],nearer:[r1.t,r1.d],tie:[r2.t,r2.d],keep}));}}}}}
console.log(`ends ${ends}, different ${diff}`);
