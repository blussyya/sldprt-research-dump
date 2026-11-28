// Claim 3 on the curves the no-resolve scan couldn't evaluate: trimmed SP_CURVE edges on blends.
// Fits only the blend surfaces those edges need (main's Fit.blendSurface, one fit shared by both
// versions), then runs main's and the seeded copy's edgeCurve the way procedural.resolve does,
// including its fallback to a fin off the blend. Compares error, span and end points.
// node a3_blend.js <file-prefix> [max seconds] [edges to skip]
const R='/home/user/solidworks-converters',SEED='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),F2=require(SEED+'/src/brep/fit'),fs=require('fs'),path=require('path');
const root='/home/user/sldprt-research-dump/test files online',pre=process.argv[2],budget=(+process.argv[3]||400)*1000,T0=Date.now();
let file;for(const y of fs.readdirSync(root))if(fs.statSync(path.join(root,y)).isDirectory())for(const f of fs.readdirSync(path.join(root,y)))if(f.startsWith(pre))file=path.join(root,y,f);
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed),tol=1e-8;
const blendish=s=>s.type==='blend'||s.type==='blendBound'||(s.type==='offset'&&blendish(s.basis));
const facesOfEdge=new Map();for(const f of M.faces)for(const l of f.loops)for(const co of l.coedges){if(!facesOfEdge.has(co.edge))facesOfEdge.set(co.edge,[]);facesOfEdge.get(co.edge).push(f);}
const memo=new Map();
function fitted(s,e){const f=(facesOfEdge.get(e.id)||[]).find(x=>x.surface===s);if(!f)return null;const k=f.id;if(!memo.has(k))memo.set(k,F.blendSurface(s,f,M,{tolerance:tol}).surface);return memo.get(k);}
const sel=[...M.edges.values()].filter(e=>e.v&&e.v[0]!==e.v[1]&&e.curve.type==='trimmed'&&e.curve.basis.type==='spcurve'&&e.curve.basis.surface.type==='blend');
console.log(path.basename(file),'trimmed SP_CURVE edges on blends',sel.length);
let same=0,diff=0;const skip=+(process.argv[4]||0);
for(const e of sel.slice(skip)){if(Date.now()-T0>budget){console.log('time budget reached');break;}
  const c0=e.curve.basis;let fs2;try{fs2=fitted(c0.surface,e);}catch(err){console.log('edge',e.id,'blend fit threw',err.message);continue;}
  if(!fs2){console.log('edge',e.id,'no face on that blend');continue;}
  const c={...c0,surface:fs2},p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p,fo={tolerance:tol,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance||0)};
  const run=FF=>{let r;try{r=FF.edgeCurve(e,c,p0,p1,fo);}catch(err){return {err:err.message};}
    if(r.error>tol)for(const pc of e.pcurves||[]){let k=pc.curve;if(k.type==='trimmed')k=k.basis;if(k.type!=='spcurve'||blendish(k.surface))continue;
      try{const r2=FF.edgeCurve(e,k,p0,p1,fo);if(r2.error<r.error)r={...r2,fromFin:pc.face};}catch(x){}}
    const a=G.curvePoint(r.curve,r.t0),b=G.curvePoint(r.curve,r.t1);let L=0,q=a;for(let i=1;i<=400;i++){const x=G.curvePoint(r.curve,r.t0+(r.t1-r.t0)*i/400);L+=G.dist(q,x);q=x;}
    return {error:r.error,fromFin:r.fromFin,len:L,a,b,mid:G.curvePoint(r.curve,(r.t0+r.t1)/2)};};
  const A=run(F),B=run(F2);
  if(A.err||B.err){console.log('edge',e.id,'main',A.err||A.error,'seed',B.err||B.error);continue;}
  const dm=G.dist(A.mid,B.mid),dl=Math.abs(A.len-B.len),changed=dm>1e-12||Math.abs(A.error-B.error)>1e-15;
  if(changed)diff++;else same++;
  console.log('edge',e.id,changed?'CHANGED':'same','main err',A.error.toExponential(3),A.fromFin?'(fin '+A.fromFin+')':'','seed err',B.error.toExponential(3),B.fromFin?'(fin '+B.fromFin+')':'','|mid diff|',dm.toExponential(2),'|len diff|',dl.toExponential(2),'len',A.len.toExponential(4));
}
console.log('same',same,'changed',diff,'time',((Date.now()-T0)/1000).toFixed(0)+'s');
