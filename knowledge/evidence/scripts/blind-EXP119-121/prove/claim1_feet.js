// Claim 1, foot level: the same warm-started feet on B-surface 15500 (short in u) and on a control
// B-surface (15923, 42x39, wide knot range), with eval.js before (894360c) and after (ab2214a).
// Query points are built at known feet: p = S(u, v) + d n, seeded from (u, v) moved by 1e-3 of the range,
// so the right answer is known: the foot is S(u, v) and the distance is |d| (inside the knot range,
// away from its edges, with d small against the curvature radius).
// Counts how often each version's plain Newton gives up (grid search follows), the CPU time, and how
// far each version's foot is from the known one.
// usage: node claim1_feet.js <out.json>
const P='/home/user/sldprt-research-dump/knowledge/evidence/scripts/blind-EXP119-121/prove/',out=process.argv[2],fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
function setup(c){const S=require(P+c+'/src'),N=require(P+c+'/src/brep/native'),G=require(P+c+'/src/geom/eval');
  const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);const by=new Map();const seen=new Set();
  (function walk(o,d){if(!o||typeof o!=='object'||seen.has(o)||d>8)return;seen.add(o);if(o.type==='bspline'&&o.ku&&o.node)by.set(o.node,o);for(const k of Object.keys(o))walk(o[k],d+1);})(M.faces.map(f=>f.surface),0);
  return {G,by};}
const versions={old:setup('conv-894360c-instr'),new:setup('conv-ab2214a-instr')};
let seed=12345;const rnd=()=>{seed=(seed*1103515245+12345)%2147483648;return seed/2147483648;};
const res={};
for(const node of [15500,15923]){
  // the same queries for both versions
  const s0=versions.old.by.get(node),G=versions.old.G,u0=s0.ku[s0.du],u1=s0.ku[s0.ctrl.length],v0=s0.kv[s0.dv],v1=s0.kv[s0.ctrl[0].length];
  const Q=[];for(let i=0;i<3000;i++){const u=u0+(u1-u0)*(0.05+0.9*rnd()),v=v0+(v1-v0)*(0.05+0.9*rnd()),e=G.bsplineSurface(s0,u,v),n=G.unit(G.cross(e.du,e.dv)),d=[0,1e-5,-1e-5][i%3];
    Q.push({p:G.add(e.p,G.mul(n,d)),q:e.p,d,near:{u:u+(u1-u0)*1e-3*(rnd()-0.5),v:v+(v1-v0)*1e-3*(rnd()-0.5)}});}
  const e0=G.bsplineSurface(s0,(u0+u1)/2,(v0+v1)/2);
  res[node]={ctrl:[s0.ctrl.length,s0.ctrl[0].length],uRange:[u0,u1],vRange:[v0,v1],metresPerUnitU:G.norm(e0.du),metresPerUnitV:G.norm(e0.dv)};
  for(const [name,V] of Object.entries(versions)){const s=V.by.get(node);
    const C={plain:0,plainNull:0,grid:0,lastUnder:0,newton(s2,p,u,v,free,r,last){if(s2!==s||free)return;this.plain++;if(!r){this.plainNull++;if(last&&last.m<1e-14)this.lastUnder++;}},project(s2,g){if(s2===s&&!g)this.grid++;}};
    globalThis.__C=C;const t=process.cpuUsage();let maxErr=0,maxDiff=0;
    const feet=Q.map(x=>{const r=V.G.surfaceInverse(s,x.p,x.near);return V.G.bsplineSurface(s,r.u,r.v).p;});
    const cpu=process.cpuUsage(t).user/1e6;globalThis.__C=null;
    feet.forEach((f,i)=>{maxErr=Math.max(maxErr,V.G.dist(f,Q[i].q));});
    res[node][name]={cpuS:cpu,plain:C.plain,plainNull:C.plainNull,nullWithLastSpatialStepUnder1e14:C.lastUnder,gridSearches:C.grid,maxDistToKnownFoot:maxErr};
    res[node][name].feet=feet;}
  let d=0;res[node].old.feet.forEach((f,i)=>{d=Math.max(d,G.dist(f,res[node].new.feet[i]));});res[node].maxOldVsNew=d;
  delete res[node].old.feet;delete res[node].new.feet;
  console.log(node,JSON.stringify(res[node]));
}
fs.writeFileSync(out,JSON.stringify(res,null,1));
