// Claim 1: fit the spine of blend 15483 (face 13093) with one commit's converter, time it, count
// foot-finder calls per surface node, and save the spine curves for comparison.
// usage: node claim1_spine.js <conv dir> <out.json> [spineOnly]
const dir=require('path').resolve(process.argv[2]),out=process.argv[3];
const S=require(dir+'/src'),N=require(dir+'/src/brep/native'),Fit=require(dir+'/src/brep/fit'),G=require(dir+'/src/geom/eval'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2013/f666f342_head_face.sldprt';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const b=M.faces.find(f=>f.id===13093).surface;if(b.node!==15483)throw Error('not 15483');
const sub=b.spine.type==='trimmed'?b.spine.basis:b.spine,b15480=sub.surfaces.find(q=>q.node===15480),b15482=b.surfaces.find(q=>q.node===15482);
const C={byNode:{},nullSamples:[],
  rec(n){return this.byNode[n]||(this.byNode[n]={plain:0,plainNull:0,free:0,freeNull:0,gridProject:0,guessProject:0,nullLastStepUnder1e14:0,nullLastStepMax:0,nullLastSuMax:0});},
  newton(s,p,u,v,free,r,last){const k=this.rec(s.node);if(free){k.free++;if(!r)k.freeNull++;return;}k.plain++;
    if(!r){k.plainNull++;if(last){if(last.m<1e-14)k.nullLastStepUnder1e14++;k.nullLastStepMax=Math.max(k.nullLastStepMax,last.m);k.nullLastSuMax=Math.max(k.nullLastSuMax,Math.abs(last.su));}
      if(this.nullSamples.length<40&&last)this.nullSamples.push({s,p,u:last.u+last.su,v:last.v+last.sv,m:last.m});}},
  project(s,guess){const k=this.rec(s.node);if(guess)k.guessProject++;else k.gridProject++;}};
const instr=/-instr$/.test(dir);if(instr)globalThis.__C=C;
const t0=process.hrtime.bigint(),c0=process.cpuUsage();
const sp=Fit.spineOf(b,1e-8);
const ms=Number(process.hrtime.bigint()-t0)/1e6,cpuS=process.cpuUsage(c0).user/1e6;
globalThis.__C=null;
// for sampled null plain feet: the grid foot the caller fell back to, vs Newton's last point
const nullCheck=C.nullSamples.map(x=>{const g=G.bsplineProject(x.s,x.p),a=G.bsplineSurface(x.s,x.u,x.v).p,q=G.bsplineSurface(x.s,g.u,g.v).p;
  return {node:x.s.node,lastStep:x.m,newtonVsGrid:G.dist(a,q),du:x.u-g.u,dv:x.v-g.v,dNewton:G.dist(a,x.p),dGrid:G.dist(q,x.p)};});
const keep=c=>({degree:c.degree,knots:c.knots,ctrl:c.ctrl});
const sp80=Fit.spineOf(b15480,1e-10),sp82=process.argv[4]==='spineOnly'?null:Fit.spineOf(b15482,1e-10);
const res={dir,instr,ms,cpuS,spineError:sp.error,spine:keep(sp.curve),spine15480:keep(sp80.curve),spine15480Error:sp80.error,spine15482:sp82?keep(sp82.curve):null,counts:C.byNode,nullCheck};
fs.writeFileSync(out,JSON.stringify(res));
console.log(JSON.stringify({dir:dir.split('/').pop(),ms,cpuS,spineError:sp.error,ctrl:sp.curve.ctrl.length,ctrl15480:sp80.curve.ctrl.length,counts:C.byNode},null,1));
console.log('null-foot samples (first 10):',JSON.stringify(nullCheck.slice(0,10)));
