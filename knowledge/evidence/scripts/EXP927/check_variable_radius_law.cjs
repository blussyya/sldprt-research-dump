'use strict';

// EXP-927. Compare the complete native spline control nets with the source-derived fillet law.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const R=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP924/read_variable_fillets.py'),root,maps]));
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,R.file+'.json.gz'))));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,ANGLE=1e-10,W=new Map();

function originalBytes(){
 for(const folder of ['test files original','test files new','test files online']){
  const dir=p.join(root,folder);
  for(const name of fs.readdirSync(dir,{recursive:true}).sort()){
   if(!name.toLowerCase().endsWith('.sldprt'))continue;
   const b=fs.readFileSync(p.join(dir,name));
   if(createHash('sha256').update(b).digest('hex')===R.file)return b;
  }
 }
 throw Error('missing fixture');
}

function scope(X,id){
 const N=new Map(X.nodes.map(n=>[n.index,n])),modifiers=new Map(),atoms=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const owner=n.values.owner;
  if(N.get(owner)?.name!=='BODY')continue;
  const value=n.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(value.length===1)(key==='ATOM_ID_2001'?atoms:modifiers).set(owner,value[0]);
 }
 const [body]=[...atoms].filter(([i,v])=>v===105&&modifiers.has(i)).map(([i])=>i);
 if(!body)throw Error('missing exact body atom');
 assert.deepEqual(topology(X).errors,[]);
 const M=build(X),F=M.faces.filter(x=>x.body===body),ids=new Set(),refs=new Map();
 for(const x of F)for(const L of x.loops)for(const e of L.coedges){
  ids.add(e.edge);
  if(!refs.has(e.edge))refs.set(e.edge,[]);
  refs.get(e.edge).push(x);
 }
 const edges=[...ids].map(i=>M.edges.get(i));
 const verts=new Map([...new Set(edges.flatMap(x=>x.v??[]))].filter(Boolean).map(i=>[i,M.vertices.get(i).p]));
 W.set(id,{body,modifier:modifiers.get(body),M,edges,refs,verts});
}

const part=P.sections(P.streams(originalBytes())[ix.streams[R.stream].name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
for(const [i,q] of part.entries()){
 if(q.kind!=='partition'||part[i+1]?.kind!=='deltas')continue;
 const b=Buffer.from(q.body),base=XT.parse(b,true);
 assert(!base.error);
 const proof=delta(Buffer.from(part[i+1].body),{bytes:b,parsed:base},XT,(g,live)=>{
  if(![13861,13909,13994,14100].includes(g.id))return;
  if(g.id===13861)assert.equal(g.to,13909);
  scope({...base,nodes:[...live.values()]},g.id);
 });
 assert(!proof.error&&!Object.keys(proof.mismatch??{}).length);
}

const B=W.get(13909),A=W.get(13861);
assert.equal(A.body,B.body);assert.equal(A.modifier,R.owner);assert.equal(B.modifier,129);
const radiusChoices=(B,C,r)=>[...B.verts].filter(([,v])=>Math.abs(G.dist(C,v)-r*Math.SQRT2)<=T);
const difference=(a,b)=>Math.abs(a-b);
const cases=[],geometry=[];
for(const q of R.rows){
 const {radius:r,centre:C}=q,Corners=radiusChoices(B,C,r);
 assert.equal(Corners.length,1);
 const [oldId,O]=Corners[0],badRadius=radiusChoices(B,C,r+1e-6).length;
 assert.equal(badRadius,0);
 const priorAlternatives=[13994,14100].map(i=>radiusChoices(W.get(i),C,r).length);
 const rays=[];
 for(const e of B.edges){
  if(e.curve.type!=='line'||!e.v?.every(Boolean)||!e.v.includes(oldId))continue;
  const N=B.verts.get(e.v.find(k=>k!==oldId)),dist=G.dist(O,N);
  if(dist<=r+T)continue;
  const X=G.add(O,G.mul(G.sub(N,O),r/dist));
  if(difference(G.dist(C,X),r)<=T)rays.push({edge:e.id,point:X});
 }
 assert(rays.length===1||rays.length===2);
 const first=rays[0].point,second=G.sub(G.add(O,C),first),X=[first,second];
 if(rays[1])assert(G.dist(rays[1].point,second)<=T);
 const S=X.map(p=>[...A.verts].filter(([,v])=>G.dist(v,p)<=T));
 assert(S.every(v=>v.length===1));
 const [i,j]=S.map(v=>v[0][0]),edges=A.edges.filter(e=>e.v?.includes(i)&&e.v?.includes(j));
 assert.equal(edges.length,1);
 const [e]=edges;let c=e.curve;
 while(c.type==='trimmed')c=c.basis;
 const U=G.sub(first,C),V=G.sub(second,C);
 const orthogonality=Math.abs(G.dot(U,V)/(r*r));
 assert(orthogonality<ANGLE);
 let arc;
 if(c.type==='circle'||c.type==='bspline'){
  const along=edgePath(e,A.M.vertices);
  const points=[0,.125,.25,.5,.75,.875,1].map(t=>G.curvePoint(along.c,along.t0+(along.t1-along.t0)*t));
  const sampleError=Math.max(...points.map(p=>difference(G.dist(p,C),r)));
  assert(sampleError<=T);
  arc={type:c.type,samples:points.length,maxMetres:sampleError,
       centreError:c.type==='circle'?G.dist(C,c.c):null,radiusBits:c.type==='circle'?Object.is(r,c.r):null};
  if(arc.type==='circle')assert(arc.centreError<=T&&arc.radiusBits);
 }else{
  assert.equal(c.type,'intersection');
  const fit=[.125,.25,.5,.75,.875].map(t=>{
   const a=t*Math.PI/2,Q=G.add(C,G.add(G.mul(U,Math.cos(a)),G.mul(V,Math.sin(a))));
   return c.surfaces.map(s=>Math.abs(G.surfaceDistance(s,Q).d));
  });
  arc={type:c.type,supports:c.surfaces.map(x=>x.type),predictorSupportMax:fit[0].map((_,i)=>Math.max(...fit.map(x=>x[i])))};
  assert(arc.predictorSupportMax.every(value=>value<=T));
 }
 geometry.push({label:q.name,r,C,O,U:G.unit(U),V:G.unit(V),trims:A.refs.get(e.id),e:e.id});
 const {centre,radius,...offsets}=q;
 cases.push({oldVertex:oldId,beforeLines:rays.map(x=>x.edge),predictedPair:[i,j],
                  maximumEndpointError:Math.max(...S.map((y,i)=>G.dist(y[0][1],X[i]))),
                  trim:e.id,orthogonality,trimsOf:A.refs.get(e.id).map(f=>f.id),priorAlternatives,
                  wrongRadius:badRadius,arc,...offsets});
}
assert.equal(new Set(cases.map(x=>x.oldVertex)).size,10);
assert.equal(new Set(cases.map(x=>x.trim)).size,10);
const smooth=t=>t*t*(3-2*t);
const wrong={linear:t=>t,quintic:t=>t*t*t*(10+t*(-15+6*t)),cos:t=>(1-Math.cos(Math.PI*t))*.5};
const counts=xs=>[...xs.reduce((m,v)=>m.set(v,(m.get(v)??0)+1),new Map()).values()];
const archive=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP926/checked.json')));
assert.equal(archive.file,R.file);assert.equal(archive.state,13909);
const result=[];
for(let i=0;i<10;i+=2){
 const R0=geometry[i],R1=geometry[i+1],row=archive.results[i/2];
 const direction=G.sub(R1.O,R0.O),axis=G.unit(direction),L=G.norm(direction);
 const {U,V}=R0, r0=R0.r,r1=R1.r;
 const [edge]=B.edges.filter(x=>x.id===row.proof.edge);
 assert(edge?.curve.type==='line');
 assert.deepEqual(row.proof.vertices,cases.slice(i,i+2).map(q=>q.oldVertex));
 const forward=G.dist(B.verts.get(row.proof.vertices[0]),R0.O)+G.dist(B.verts.get(row.proof.vertices[1]),R1.O);
 assert(forward<T);
 const faces=R0.trims.filter(v=>R1.trims.some(w=>w.id===v.id)&&v.surface.type==='bspline');
 assert.equal(faces.length,1);
 const [F]=faces,S=F.surface;
 assert.equal(S.du,2);assert.equal(S.dv,3);
 assert.equal(S.ctrl.length,3);assert.deepEqual(counts(S.ku),[3,3]);
 const columns=S.ctrl[0].length,extended=columns===7;
 assert(columns===4||extended);
 assert.deepEqual(counts(S.kv),extended?[4,3,4]:[4,4]);
 const [lo,hi]=G.surfaceRange(S)[1],span=hi-lo;
 const basisError=Math.max(Math.abs(G.dot(U,axis)),Math.abs(G.dot(V,axis)),
                           Math.abs(G.dot(U,V)),Math.abs(G.dot(G.sub(R1.C,R0.C),axis)-L));
 assert(basisError<ANGLE);
 const polar=[G.dot(U,R1.U),G.dot(V,R1.V),G.dot(U,R1.V),G.dot(V,R1.U)];
 assert((polar[0]>1-ANGLE&&polar[1]>1-ANGLE)||(polar[2]>1-ANGLE&&polar[3]>1-ANGLE));
 const priorSides=row.proof.sideFaces.map(id=>B.refs.get(edge.id).find(f=>f.id===id)?.surface);
 assert(priorSides.every(q=>q?.type==='plane'));
 const starts=[V,U].map(z=>G.sub(R0.O,G.mul(z,r0)));
 const planeErrors=priorSides.map(q=>starts.map(v=>Math.abs(G.dot(q.n,G.sub(v,q.p)))));
 const first=planeErrors[0].findIndex(v=>v<=T),second=planeErrors[1].findIndex(v=>v<=T);
 assert(first>=0&&second===1-first&&planeErrors[0][second]>T&&planeErrors[1][first]>T);
 const reverseUFromNames=first===1;
 const directions=[];
 for(const reverseU of [false,true])for(const reverseV of [false,true])for(const ext of extended?['start','end']:['none']){
  const limits=ext==='none'?[0,1]:ext==='start'?[-.2,1]:[0,1.2];
  const base=reverseU?[U,[0,0,0],V]:[V,[0,0,0],U];
  let gridError=0,weightsError=0;
  for(let k=0;k<3;k++)for(let j=0;j<columns;j++){
   const g=(S.kv[j+1]+S.kv[j+2]+S.kv[j+3])/3,x=(g-lo)/span;
   const t=limits[0]+(limits[1]-limits[0])*(reverseV?1-x:x);
   const q=reverseV?columns-1-j:j,r=r0===r1?r0:q<=1?r0:r1;
   const want=G.sub(G.add(R0.O,G.mul(direction,t)),G.mul(base[k],r));
   gridError=Math.max(gridError,G.dist(want,S.ctrl[k][j]));
   weightsError=Math.max(weightsError,Math.abs(S.weights[k][j]-(k===1?Math.SQRT1_2:1)));
  }
  const domainError=Math.abs(L*(limits[1]-limits[0])-span);
  directions.push({reverseU,reverseV,extension:ext,gridError,weightsError,domainError,limits,base});
 }
 directions.sort((a,b)=>a.gridError-b.gridError);
 const [best,negative]=directions;
 assert(best.gridError<T&&best.weightsError<1e-15&&best.domainError<T&&negative.gridError>T);
 assert(best.reverseU===reverseUFromNames&&!best.reverseV);
 if(extended)assert(best.extension==='start'&&r0===r1);
 const arcMidKnotError=extended?Math.abs(S.kv[4]-lo-L*.2):0;
 assert(arcMidKnotError<T);
 const errors={smooth:0,linear:0,quintic:0,cos:0};
 let samples=0;
 for(let k=1;k<=15;k++)for(let j=1;j<=7;j++){
  const t=k/16,u=j/8,y=(t-best.limits[0])/(best.limits[1]-best.limits[0]),v=lo+y*span;
  const Q=G.surfaceEval(S,u,v).p,O=G.add(R0.O,G.mul(direction,t));
  const q0=(1-u)*(1-u),q1=2*u*(1-u)*Math.SQRT1_2,q2=u*u,div=q0+q1+q2;
  const d=G.mul(G.add(G.mul(best.base[0],q0),G.mul(best.base[2],q2)),1/div);
  for(const [name,fn] of Object.entries({smooth,...wrong})){
   const r=r0+(r1-r0)*fn(t),p=G.sub(O,G.mul(d,r));
   errors[name]=Math.max(errors[name],G.dist(p,Q));
  }
  samples++;
 }
 assert(errors.smooth<T);
 if(r0!==r1)assert(errors.linear>1e-5&&errors.quintic>1e-6&&errors.cos>1e-6);
 const {limits,base,...controls}=best;
 result.push({labels:[R0.label,R1.label],edge:edge.id,face:F.id,columns,controlPoints:3*columns,
              controls,priorPlaneErrors:planeErrors,arcMidKnotError,basisError,samples,errors});
}
console.log(JSON.stringify({file:R.file,feature:R.owner,state:13861,prior:13909,bands:result},null,2));
