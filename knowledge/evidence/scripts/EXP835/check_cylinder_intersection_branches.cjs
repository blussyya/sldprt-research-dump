'use strict';

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,input,rings]=process.argv.slice(2).map(x=>p.resolve(x));
const candidate=JSON.parse(fs.readFileSync(input));
const known=new Set(fs.readFileSync(rings,'utf8').trim().split('\n').map(x=>JSON.parse(x))
                   .filter(x=>x.matching.length).map(x=>JSON.stringify([x.file,x.stream,x.frame])));
const K=candidate.candidates.filter(q=>q.indexed&&!known.has(JSON.stringify([q.file,q.stream,q.offset])));
const X=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
const add=(a,b)=>a.map((x,j)=>x+b[j]);
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const mul=(a,s)=>a.map(v=>v*s);
const norm=(a)=>Math.hypot(...a);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const perp=(a,n)=>sub(a,mul(n,dot(a,n)));
const edgeIds=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
const unit=a=>mul(a,1/norm(a));
const trim=e=>{let c=e.curve;while(c?.type==='trimmed')c=c.basis;return c;};
const collinear=(P,Q,U)=>norm(perp(sub(P,Q),U))<=T;
const parallel=(U,V)=>Math.abs(Math.abs(dot(U,V))-1)<=A;

const work=new Map(), seen=new Set();
for(const q of K){
 if(!work.has(q.file))work.set(q.file,[]);
 work.get(q.file).push({...q,O:q.world[0],U:unit(sub(q.world[1],q.world[0]))});
}
if(K.length!==46)throw Error('expected 23 indexed profiles without an origin ring');

function compare(q,other,chart,vertices,start,end,surfaces){
 const {O,U}=q,W=other.a,B=perp(U,W),aa=dot(B,B);
 if(aa<1e-12)throw Error('parallel cylinder supports');
 const widths=[...new Set(chart.map(v=>v.length))].sort();
 if(widths.some(v=>v!==3&&v!==11))throw Error('unchecked chart item width');
 // Replayed wide samples carry XYZ followed by the EXP-663 fields.
 const xyz=chart.map(v=>v.slice(0,3));
 const samples=[...xyz,...vertices];
 if(samples.some(v=>v.length!==3||v.some(k=>!Number.isFinite(k))))throw Error('nonfinite chart position');
 const e0=unit(perp(sub(q.world[3],O),U)),e1=cross(U,e0);
 const angles=xyz.map(x=>Math.atan2(dot(sub(x,O),e1),dot(sub(x,O),e0)));
 const turns=[0];
 for(let j=1;j<angles.length;j++){
  const a=angles[j]-angles[j-1];
  turns.push(turns[j-1]+Math.atan2(Math.sin(a),Math.cos(a)));
 }
 const sweep=turns.at(-1),step=sweep/(turns.length-1);
 const uniformDeviation=Math.max(...turns.map((q,j)=>Math.abs(q-j*step)));
 const axisCosine=Math.abs(dot(U,W)),axisGap=Math.abs(dot(sub(other.p,O),unit(cross(U,W))));
 if(!(uniformDeviation>1e-5)||axisCosine>A||axisGap>T)throw Error('unexpected angular samples or supports');
 function fit(x,r){
  const V=sub(x,O);
  const D=unit(perp(V,U));
  const S=add(O,mul(D,r)),H=perp(sub(S,other.p),W);
  const bb=dot(H,B),cc=dot(H,H)-other.r**2;
  const discr=bb**2-aa*cc;
  if(!Number.isFinite(discr)||discr<0)return null;
  const rt=Math.sqrt(discr), roots=[(-bb-rt)/aa,(-bb+rt)/aa];
  return roots.map(t=>norm(sub(add(S,mul(U,t)),x)));
 }
 const values=samples.map(x=>fit(x,q.radius));
 if(values.some(v=>!v||v.some(x=>!Number.isFinite(x)))||!chart.length)throw Error('chart point outside both cylinder branches');
 if(![start,end].every(v=>['H','L'].includes(v?.type)&&[3,11].includes(v.p?.length)&&v.p.slice(0,3).every(Number.isFinite)))
  throw Error('unchecked intersection limits');
 const [first,last]=[start.p.slice(0,3),end.p.slice(0,3)];
 const seed=fit(first,q.radius),closing=fit(last,q.radius);
 if(!seed||!closing||[...seed,...closing].some(x=>!Number.isFinite(x)))
  throw Error('nonfinite branch limits');
 const branch=seed[0]<=seed[1]?0:1;
 const limitDistance=Math.max(norm(sub(first,xyz[0])),norm(sub(last,xyz.at(-1))));
 const limitResidual=Math.max(seed[branch],closing[branch]);
 let falseUnsigned=0,angularSteps=0;
 const gradient=(S,p)=>unit(perp(sub(p,S.p),S.a));
 if(surfaces.some(S=>S.sense!==1&&S.sense!==-1))throw Error('unchecked surface sense');
 for(let j=1;j<xyz.length;j++){
  const p=xyz[j-1],around=cross(U,unit(perp(sub(p,O),U)));
  const first=gradient(surfaces[0],p),second=gradient(surfaces[1],p);
  const direction=cross(first,second);
  const positive=dot(direction,around),signed=positive*surfaces[0].sense*surfaces[1].sense;
  const observed=turns[j]-turns[j-1];
  if(!Number.isFinite(signed)||Math.abs(signed)<A||signed*observed<=0)
   throw Error('oriented normals do not predict the angular step');
  falseUnsigned+=positive*observed<0;
  angularSteps++;
 }
 const angle=v=>Math.atan2(dot(sub(v,O),e1),dot(sub(v,O),e0));
 const angleSign=Math.sign(dot(cross(U,unit(perp(sub(first,O),U))),
                   cross(mul(gradient(surfaces[0],first),surfaces[0].sense),
                         mul(gradient(surfaces[1],first),surfaces[1].sense))));
 const tau=2*Math.PI, closed=start.type==='H'&&end.type==='H';
 if(closed?norm(sub(first,last))>T:!(start.type==='L'&&end.type==='L'))throw Error('unchecked limit pair');
 const orientedDifference=((angleSign*(angle(last)-angle(first)))%tau+tau)%tau;
 const predictedSweep=angleSign*(closed?tau:orientedDifference);
 const sweepResidual=Math.abs(predictedSweep-sweep);
 if(!angleSign||sweepResidual>1e-9)throw Error('limit and normal directions do not predict the sweep');
 if(limitDistance>T||limitResidual>T||seed[1-branch]<=T)throw Error('limit did not select one branch');
 const largest=Math.max(...values.map(q=>q[branch]));
 const opposite=Math.max(...values.map(q=>q[1-branch]));
 const perturbed=samples.map(x=>fit(x,q.radius+1e-6));
 const control=perturbed.every(q=>q&&q[branch]<=T);
 if(largest>T||opposite<=T||control)throw Error('intersection branch control failed');
 return {chartPoints:chart.length,vertices:vertices.length,branch,maxMetres:largest,
         oppositeMatches:values.filter(q=>q[1-branch]<=T).length,shiftedRadiusPass:control,
         widths,axisCosine,axisGap,limitDistance,limitResidual,angularSteps,falseUnsigned,predictedSweepRad:predictedSweep,sweepResidualRad:sweepResidual,limitTypes:[start.type,end.type],sweepRad:sweep,uniformDeviationRad:uniformDeviation};
}

function inspect(cases,parsed,state,output){
 if(topology(parsed).errors.length)return;
 const M=build(parsed),F=new Map(M.faces.map(f=>[f.id,edgeIds(f)]));
 for(const q of cases)for(const f of M.faces){
  const S=f.surface;
  if(S.type!=='cylinder'||Math.abs(S.r-q.radius)>T||!parallel(S.a,q.U)||!collinear(S.p,q.O,q.U))continue;
  for(const i of F.get(f.id)){
   const E=M.edges.get(i),C=trim(E);
   if(C.type!=='intersection')continue;
   const others=M.faces.filter(g=>g.id!==f.id&&F.get(g.id).has(i));
   if(others.length!==1||others[0].surface.type!=='cylinder')throw Error('unexpected intersection supports');
   const g=others[0],S2=g.surface;
   const matches=(x,y)=>x.type==='cylinder'&&Math.abs(x.r-y.r)<=T&&parallel(x.a,y.a)&&collinear(x.p,y.p,y.a);
   if(C.surfaces.length!==2||![C.surfaces,[...C.surfaces].reverse()].some(v=>matches(v[0],S)&&matches(v[1],S2)))
    throw Error('intersection support references disagree with native FINs');
   const points=(E.v??[]).flatMap(k=>k?[M.vertices.get(k).p]:[]);
   const result=compare(q,S2,C.chart,points,C.start,C.end,C.surfaces);
   output.push({file:q.file,save:q.save,stream:q.stream,frame:q.offset,axis:q.axis,
     state,face:f.id,otherFace:g.id,edge:i,...result});
  }
 }
}

let count=0;
const output=[];
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 if(!fs.existsSync(dir))continue;
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(b).digest('hex');
  if(!work.has(h)||seen.has(h))continue;
  seen.add(h);
  const cases=work.get(h),F=P.streams(b),index=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const k of new Set(cases.map(q=>q.stream))){
   const s=index.streams[k],local=cases.filter(q=>q.stream===k);
   const parts=P.sections(F[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
   if(parts.error)throw Error('part framing');
   count++;
   for(const [j,b] of parts.out.entries()){
    if(b.kind!=='partition')continue;
    const bytes=Buffer.from(b.body),parsed=X.parse(bytes,true);
    if(parsed.error)throw Error('partition decode');
    const next=parts.out[j+1];
    inspect(local,parsed,'final:'+j,output);
    if(next?.kind!=='deltas')continue;
    const d=delta(Buffer.from(next.body),{bytes,parsed},X,(g,live)=>
      inspect(local,{...parsed,nodes:[...live.values()]},g.id,output));
    if(d.error||Object.keys(d.mismatch??{}).length)throw Error('native replay '+JSON.stringify(d.error??d.mismatch));
   }
  }
 }
}
if(seen.size!==work.size||output.length!==44)throw Error('unexpected corpus coverage');
const unique=new Set(output.map(r=>JSON.stringify([r.file,r.stream,r.frame,r.axis,r.edge])));
console.log(JSON.stringify({parts:seen.size,streams:count,appearances:output.length,uniqueEdges:unique.size,
 records:new Set(output.map(r=>JSON.stringify([r.file,r.stream,r.frame,r.axis]))).size,
 chartPoints:output.reduce((n,r)=>n+r.chartPoints,0),trimVertices:output.reduce((n,r)=>n+r.vertices,0),
 oppositeSampleMatches:output.reduce((n,r)=>n+r.oppositeMatches,0),
 angularSteps:output.reduce((n,r)=>n+r.angularSteps,0),
 unsignedOrientationMisses:output.reduce((n,r)=>n+r.falseUnsigned,0),
 unsignedOrientationMissCurves:output.filter(r=>r.falseUnsigned).length,
 maxMetres:Math.max(...output.map(r=>r.maxMetres)),maxLimitResidual:Math.max(...output.map(r=>r.limitResidual)),
 maxLimitEndpointDistance:Math.max(...output.map(r=>r.limitDistance)),
 maxSweepResidualRad:Math.max(...output.map(r=>r.sweepResidualRad)),
 uniformDeviationRad:[Math.min(...output.map(r=>r.uniformDeviationRad)),Math.max(...output.map(r=>r.uniformDeviationRad))],
 checkedClosedAppearances:output.filter(r=>Math.abs(Math.abs(r.sweepRad)-2*Math.PI)<1e-9).length,
 maxAxisCosine:Math.max(...output.map(r=>r.axisCosine)),maxAxisGapMetres:Math.max(...output.map(r=>r.axisGap)),rows:output}));
