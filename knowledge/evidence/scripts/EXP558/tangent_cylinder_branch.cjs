'use strict';

// EXP-558. Derive a closed intersection branch from two stored cylinders.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const [fixture,reader,chart]=process.argv.slice(2).map(x=>path.resolve(x));
const load=n=>require(path.join(reader,'src',n));
const P=load('parasolid/partition');
const N=load('brep/native');
const G=load('geom/eval');
const cv={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};
const {add,sub,mul,dot,norm,dist}=G;
const bytes=fs.readFileSync(fixture);
const sha=crypto.createHash('sha256').update(bytes).digest('hex');
if(sha!=='4e9cf194f8e7d5f86426ad27ba0ff79236acdb75fa8f910c4351abd578e157d0')throw Error('wrong fixture');
const all=Object.fromEntries(Object.entries(P.streams(bytes,cv)).filter(([name])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(name)));
const cfg=P.extractPrimary(bytes,all,cv);
const n=N.build(P.assemble(all,cfg.name,cv,{}).parsed);
const e=n.edges.get(1444);
const c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
const [A,B]=c.surfaces.slice().sort((a,b)=>b.r-a.r);
const {a}=A;
const b=B.a;
const perpendicular=dot(a,b);
const pA=add(A.p,mul(a,dot(sub(B.p,A.p),a)));
const pB=add(B.p,mul(b,dot(sub(A.p,B.p),b)));
const diff=sub(pB,pA),d=norm(diff),w=mul(diff,1/d);
const roundoff=A.r-d-B.r;
const arithmeticBound=64*Number.EPSILON*A.r;
if(A.type!=='cylinder'||B.type!=='cylinder'||Math.abs(perpendicular)>1e-12||!d||Math.abs(roundoff)>arithmeticBound)throw Error('not perpendicular with internal tangency');

const choice=c.chart.map(p=>Math.sign(dot(sub(p,pA),b)));
const tag=choice[0];
if(tag===0||choice.some(x=>x!==tag))throw Error('chart crosses branch');
const turn=p=>{
  const v=sub(p,pB);
  return Math.atan2(dot(v,a),dot(v,w));
};
const TAU=2*Math.PI;
const signedStep=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a));
const endpoints=c.chart.map(turn);
const observedAngle=endpoints.slice(1).reduce((s,z,i)=>s+signedStep(endpoints[i],z),0);
const turnSign=Math.sign(observedAngle);
function onBranch(theta,sign){
  // At tangency R−y = 2r sin²(theta/2), without subtracting nearly equal floats.
  const low=2*B.r*Math.sin(theta/2)**2;
  const high=A.r+d+B.r*Math.cos(theta);
  const x=sign*Math.sqrt(Math.max(0,low*high));
  return add(pB,add(mul(w,B.r*Math.cos(theta)),add(mul(a,B.r*Math.sin(theta)),mul(b,x))));
}
const match=(s)=>c.chart.map(p=>dist(p,onBranch(turn(p),s)));
const correct=match(tag),other=match(-tag);
const vertex=n.vertices.get(e.v[0]).p;
const interval=4096;
const oracle=Array.from({length:interval+1},(_,i)=>onBranch(turnSign*i*TAU/interval,tag));
const rawLimitError=[vertex,c.start.p,c.end.p].map(p=>Math.max(dist(oracle[0],p),dist(oracle.at(-1),p)));
const maxResidual=Math.max(...oracle.flatMap(p=>[A,B].map(s=>Math.abs(G.surfaceDistance(s,p).d))));
const chord=oracle.slice(1).reduce((s,x,i)=>s+dist(x,oracle[i]),0);
const comparison=oracle.filter((_,i)=>i%64===0);
if(chart)fs.writeFileSync(chart,JSON.stringify({points:comparison}));
console.log(JSON.stringify({part:sha.slice(0,8),edge:e.id,radiiMetres:[A.r,B.r],axisDot:perpendicular,axisGapMetres:d,
  tangencyResidualMetres:roundoff,roundoffBarMetres:arithmeticBound,observedChartTurnRadians:observedAngle,chartSampleCount:c.chart.length,
  chartMaxReproductionMetres:Math.max(...correct),oppositeBranchMinMetres:Math.min(...other),
  oppositeBranchMaxMetres:Math.max(...other),oppositeBranchWithinMicrometre:other.filter(g=>g<=1e-6).length,
  sampledPoints:oracle.length,maxCylinderResidualMetres:maxResidual,rawLimitErrorMetres:rawLimitError,
  denseChordLengthMetres:chord,referenceSampleCount:comparison.length},null,2));
