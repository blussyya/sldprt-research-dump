'use strict';

// EXP-857. Recover the ruled surface rows and test the saved screw guide as a transport.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [file,maps,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const {build}=require(p.join(reader,'src/brep/native'));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {topology}=require(p.join(reader,'src/parasolid/topology')),{delta}=require('../EXP659/delta_with_forks.cjs');
const G=require(p.join(reader,'src/geom/eval')),{curvePoint,dist,sub,mul,add}=G;
const inputs=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP856/checked-wires.json'),'utf8'));
const raw=fs.readFileSync(file),hash=createHash('sha256').update(raw).digest('hex');
const saved=inputs.result.find(q=>q.file===hash&&q.save===10000);
assert(saved);
const S=P.streams(raw),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
const name=ix.streams[7].name,archive=Buffer.from(S[name]);
function embedded(start){
 const k=P.sections(archive,start).out[0];assert.equal(k.kind,'plain');
 const x=X.parse(k.body,true);assert(!x.error);assert.deepEqual(topology(x).errors,[]);
 return build(x);
}
const pr=embedded(saved.consumingCopy.profile),g=embedded(saved.guides[0].start).edges.get(saved.guides[0].edge).curve;
const native=P.sections(Buffer.from(S[name.replace(/-ResolvedFeatures$/,'-Partition')]),0).out;
let state;
for(const [j,s] of native.entries()){
 if(s.kind!=='partition'||native[j+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
 assert(!parsed.error);
 const d=delta(Buffer.from(native[j+1].body),{bytes,parsed},X,(q,live)=>{
  if(q.id!==7726)return;
  assert(!state);
  const r={...parsed,nodes:[...live.values()]};
  assert.deepEqual(topology(r).errors,[]);
  state=build(r);
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
}
assert(state);
const F=state.faces.filter(q=>q.surface.type==='bspline').sort((a,b)=>a.id-b.id);
assert.deepEqual(F.map(q=>q.id),[936,939,942]);
const exact=(a,b)=>Array.isArray(a)&&Array.isArray(b)?a.length===b.length&&a.every((w,j)=>exact(w,b[j])):Object.is(a,b);
const guideKnots=g.knots,base=263,k=F[0].surface.kv,U=[...new Set(k)];
const ticks=[0,4,...Array.from({length:144},(_,i)=>11+7*i),1022,1032,1042,1052];
assert.equal(U.length,150);assert.equal(guideKnots.length,270);
assert.deepEqual(k.slice(0,4),[0,0,0,0]);assert.deepEqual(k.slice(-4),[1,1,1,1]);
for(let j=1;j+1<U.length;j++)assert.equal(k.filter(x=>Object.is(x,U[j])).length,2);
const gridError=Math.max(...U.map((v,i)=>Math.abs(v-ticks[i]/(4*base))));
const guideGridError=Math.max(...[...new Set(guideKnots)].map((v,i)=>Math.abs(v-i/base)));
assert(gridError<1e-13&&guideGridError<1e-13);
const CC=new Map(),sources=[];
let largest=0,wrong=0;
for(const f of F){
 const s=f.surface;assert.deepEqual([s.du,s.dv,s.weights],[1,3,null]);
 assert(exact(s.ku,[0,0,1,1])&&exact(s.kv,k));
 assert.equal(s.ctrl.length,2);
 const out={face:f.id,rows:[],samples:0,maxSurfaceError:0,swappedControlError:0};
 const curves=s.ctrl.map(row=>{
  assert.equal(row.length,300);
  const hits=[...pr.vertices].filter(([,v])=>exact(v.p,row[0]));
  assert.equal(hits.length,1);
  const [i,pt]=hits[0],c={type:'bspline',ctrl:row,degree:3,knots:k,weights:null};
  if(CC.has(i))assert(exact(CC.get(i).ctrl,c.ctrl));
  CC.set(i,c);
  const e=f.loops.flatMap(q=>q.coedges.map(a=>a.edge)).map(id=>state.edges.get(id))
    .filter(v=>v.curve.type==='bspline'&&exact(v.curve.knots,c.knots)&&exact(v.curve.ctrl,row));
  assert(e.length<=1);
  out.rows.push([i,e.length?e[0].id:null]);
  return c;
 });
 for(let v=0;v<=1024;v++){
  const t=v/1024,q=curves.map(c=>curvePoint(c,t));
  for(const u of [0,.125,.25,.5,.75,.875,1]){
   const a=G.surfaceEval(s,u,t).p;
   out.samples++;
   out.maxSurfaceError=Math.max(out.maxSurfaceError,dist(add(mul(q[0],1-u),mul(q[1],u)),a));
   out.swappedControlError=Math.max(out.swappedControlError,dist(add(mul(q[1],1-u),mul(q[0],u)),a));
  }
 }
 largest=Math.max(largest,out.maxSurfaceError);wrong=Math.max(wrong,out.swappedControlError);
 sources.push(out);
}
assert.deepEqual(sources.map(s=>s.rows),[[[5,893],[15,null]],[[10,null],[2,890]],[[2,890],[5,893]]]);
assert(largest<1e-16&&wrong>4e-5);
const S0=new Map([...pr.vertices].map(([i,q])=>[i,q.p]));
const W=(id,j)=>CC.get(id).ctrl[j],dz=S0.get(2)[2]-S0.get(5)[2],shift=S0.get(15)[2]-S0.get(10)[2];
const heldBack=[];
for(let j=0;j<300;j++){
 const d=mul(sub(W(2,j),W(5,j)),1/dz);
 heldBack.push(dist(add(W(10,j),mul(d,shift)),W(15,j)));
}
const heldBackError=Math.max(...heldBack);assert(heldBackError>1e-9&&heldBackError<2e-9);
const q0=curvePoint(g,0),r0=Math.hypot(q0[0],q0[1]),TAU=2*Math.PI,N=8192;
const sampled=Array.from({length:N+1},(_,j)=>curvePoint(g,j/N));
function angles(ps){
 let winding=0,prev;
 return ps.map(v=>{
  const q=Math.atan2(-v[0],v[1]);
  if(prev!==undefined&&q-prev>Math.PI)winding--;
  if(prev!==undefined&&q-prev< -Math.PI)winding++;
  prev=q;
  return q+winding*TAU;
 });
}
const a=angles(sampled);
function guideAt(theta){
 if(theta>a[0]+1e-12||theta<a.at(-1)-1e-12)return null;
 let l=0,r=N;
 while(l+1<r){const m=(l+r)>>1;if(a[m]>=theta)l=m;else r=m;}
 const t=(l+(theta-a[l])/(a[r]-a[l]))/N;
 const p=curvePoint(g,Math.max(0,Math.min(1,t)));
 assert(Math.abs(Math.atan2(-p[0],p[1])-theta-TAU*Math.round((Math.atan2(-p[0],p[1])-theta)/TAU))<1e-6);
 return p;
}
const guide=[];
for(const [i,c] of [...CC].sort((a,b)=>a[0]-b[0])){
 const r=Math.hypot(...S0.get(i).slice(0,2)),dz=S0.get(i)[2]-q0[2];
 const native=Array.from({length:N+1},(_,j)=>curvePoint(c,j/N)),thetas=angles(native);
 let rigid=0,scale=0,axial=0,samples=0,negative=0,rigidAt=null;
 for(const [j,b] of native.entries()){
  const q=guideAt(thetas[j]);
  if(!q)continue;
  const R=Math.hypot(q[0],q[1]),H=q[2]+dz;
  const err=dist([r*q[0]/R,r*q[1]/R,H],b);
  if(err>rigid){rigid=err;rigidAt=j/N;}
  scale=Math.max(scale,dist([r*q[0]/r0,r*q[1]/r0,H],b));
  axial=Math.max(axial,Math.abs(H-b[2]));
  negative=Math.max(negative,dist([-r*q[0]/R,r*q[1]/R,H],b));
  samples++;
 }
 assert(samples>=N&&rigid>3e-6&&rigid<4e-6&&scale>3e-6&&scale<4e-6&&axial<7e-8&&negative>2e-3);
 guide.push({vertex:i,samples,rigid,rigidAt,scaled:scale,axial,reversedAngularError:negative});
}
console.log(JSON.stringify({file:hash,native:7726,guideGridError,gridError,guideKnotSpans:263,
                            ruledKnotSpans:149,sources,heldBackError,guide}));
