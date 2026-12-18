'use strict';

// EXP-922. Measure principal curvatures in the six closed native spline trim charts.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const R=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP921/read_radius_candidates.py'),
 root,maps,p.join(__dirname,'../EXP920/checked-original.json.xz'),'original']));
const A=JSON.parse(zunpack(p.join(__dirname,'../EXP921/checked-original.json.xz')));
const [row]=R.filter(q=>q.owner===370&&q.name==='D1'),[part]=A.records.filter(q=>q.file===row.file&&q.stream===row.stream);
const [measured]=part.results.filter(q=>q.owner===row.owner&&q.valueAt===row.valueAt);
const [native]=measured.hits, wanted=new Set(native.otherOwned.map(q=>q.face));
function zunpack(f){return execFileSync('xz',['-d','-c',f]);}

function crosses(u,v,P){
 let inside=false;
 for(let i=0,j=P.length-1;i<P.length;j=i++){
  const a=P[i],b=P[j];
  if((a[1]>v)!==(b[1]>v)&&u<(b[0]-a[0])*(v-a[1])/(b[1]-a[1])+a[0])inside=!inside;
 }
 return inside;
}

function radii(S,u,v,hu,hv){
 const at=(a,b)=>G.surfaceEval(S,u+a,v+b),d=(a,b,h)=>G.mul(G.sub(a,b),.5/h);
 const x=at(0,0),up=at(hu,0),um=at(-hu,0),vp=at(0,hv),vm=at(0,-hv),{du,dv}=x;
 const n=G.unit(G.cross(du,dv)),F=G.dot(du,dv),E=G.dot(du,du),L=G.dot(dv,dv),det=E*L-F*F;
 if(det<=1e-14*E*L)return [];
 const a=G.dot(n,d(up.du,um.du,hu)),b=G.dot(n,d(vp.du,vm.du,hv)),c=G.dot(n,d(vp.dv,vm.dv,hv));
 const H=(a*L+c*E-2*b*F)/(2*det),K=(a*c-b*b)/det,root=Math.sqrt(Math.max(0,H*H-K));
 return [H-root,H+root].map(z=>Math.abs(1/z));
}

function curvature(f,M,r){
 const S=f.surface,W=G.surfaceRange(S),delta=W.map(([a,b])=>b-a),h=delta.map(d=>d*1e-5),grid=60;
 const polys=[];let maxGap=0;
 for(const L of f.loops){
  const Q=[];
  for(const c of L.coedges){
   const e=M.edges.get(c.edge),P=edgePath(e,M.vertices);
   const [a,b]=c.sense?[P.t0,P.t1]:[P.t1,P.t0];
   const tP=[];
   for(let j=0;j<=48;j++){
    const t=a+(b-a)*j/48;
    if(P.c.type==='spcurve'&&P.c.surface===S)tP.push(G.curvePoint(P.c.c2,t));
    else{
     const {u,v}=G.surfaceInverse(S,G.curvePoint(P.c,t));
     tP.push([u,v]);
    }
   }
   if(Q.length)maxGap=Math.max(maxGap,G.dist([Q.at(-1)[0],Q.at(-1)[1],0],[tP[0][0],tP[0][1],0]));
   Q.push(...tP);
  }
  maxGap=Math.max(maxGap,Math.hypot(Q[0][0]-Q.at(-1)[0],Q[0][1]-Q.at(-1)[1]));
  polys.push(Q);
 }
 const R=[];
 for(let i=1;i<grid;i++)for(let j=1;j<grid;j++){
  const u=W[0][0]+delta[0]*i/grid,v=W[1][0]+delta[1]*j/grid;
  if(![[0,0],[1,0],[-1,0],[0,1],[0,-1]].every(([x,y])=>polys.reduce((a,p)=>a^crosses(u+x*delta[0]*.005,v+y*delta[1]*.005,p),0)))continue;
  if(S.ku.some(z=>Math.abs(z-u)<h[0]*2)||S.kv.some(z=>Math.abs(z-v)<h[1]*2))continue;
  const a=radii(S,u,v,...h),b=radii(S,u,v,...h.map(x=>x*.5));
  if(a.length!==2||b.length!==2||!a.every(Number.isFinite)||!b.every(Number.isFinite))continue;
  const pick=(a,w)=>Math.min(...a.map(z=>Math.abs(z-w)));
  R.push([pick(a,r),pick(b,r),pick(b,r+1e-6),Math.abs(pick(a,r)-pick(b,r)),b.sort((a,b)=>Math.abs(a-r)-Math.abs(b-r))[0]]);
 }
 let counts=[1e-9,1e-8,1e-7,1e-6,1e-5].map(z=>R.filter(r=>r[1]<=z).length);
 return {total:R.length,maxGap,counts,max:R.length?Math.max(...R.map(r=>r[1])):null,
         min:R.length?Math.min(...R.map(r=>r[1])):null,
         controls:R.filter(x=>x[2]<=1e-9).length,
         within1nm:R.filter(x=>x[3]<=1e-9).length,
         closestRadius:R.length?R.reduce((a,b)=>a[1]<b[1]?a:b)[4]:null,
         worstStep:R.length?Math.max(...R.map(r=>r[3])):null};
}


const raw=partBytes(root,row.file),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,row.file+'.json.gz'))));
const stream=ix.streams[row.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
const sec=P.sections(P.streams(raw)[stream],0).out,b=Buffer.from(sec[native.segment].body);
const base=XT.parse(b,true);
assert(!base.error);
let result;
const d=delta(Buffer.from(sec[native.segment+1].body),{bytes:b,parsed:base},XT,(g,live)=>{
 if(g.id!==native.state)return;
 assert.equal(g.to,native.prior);
 const V={...base,nodes:[...live.values()]},M=build(V);
 assert.deepEqual(topology(V).errors,[]);
 const N=new Map(V.nodes.map(x=>[x.index,x]));
 result=[...wanted].sort((a,b)=>a-b).map(i=>{
  const x=N.get(i),v=x.values,body=N.get(v.shell??v.front_shell).values.body;
  assert.equal(body,native.body);assert.equal(N.get(v.surface).name,'B_SURFACE');
  const [f]=M.faces.filter(f=>f.body===body&&f.displayId===(v.section_node_id??v.node_id));
  assert(f);
  return {face:i,chart:curvature(f,M,row.value)};
 });
});
assert(!d.error&&!Object.keys(d.mismatch??{}).length&&result?.length===8);
const included=result.filter(q=>q.chart.maxGap<=1e-8);
assert.equal(included.length,6);
assert(included.every(({chart:q})=>q.min>0.00049&&q.worstStep<1e-9&&q.within1nm===q.total&&q.counts.every(n=>n===0)));

function partBytes(root,h){
 for(const dir of ['test files original','test files new','test files online']){
  const location=p.join(root,dir);
  for(const f of fs.readdirSync(location,{recursive:true}).sort()){
   if(!f.toLowerCase().endsWith('.sldprt'))continue;
   const b=fs.readFileSync(p.join(location,f));
   if(createHash('sha256').update(b).digest('hex')===h)return b;
  }
 }
 throw Error('missing fixture');
}

const O=[0,0,0],D=[0,0,1],X=[1,0,0],r=row.value,control=[];
for(const S of [{type:'cylinder',p:O,a:D,x:X,r},{type:'sphere',c:O,a:D,x:X,r},{type:'torus',c:O,a:D,x:X,r,R:.021}]){
 const residuals=[];
 for(const u of [.3,.7,1.1])for(const v of [.27,.73,1.13]){
  residuals.push(Math.min(...radii(S,u,v,1e-5,1e-5).map(x=>Math.abs(x-r))));
 }
 const worst=Math.max(...residuals);assert(worst<1e-9);
 control.push({type:S.type,count:residuals.length,worst});
}
console.log(JSON.stringify({file:row.file,owner:row.owner,state:native.state,prior:native.prior,control,
 closedChartPoints:included.reduce((s,q)=>s+q.chart.total,0),
 matchedRadius:included.reduce((s,q)=>s+q.chart.counts[4],0),cases:result},null,2));
