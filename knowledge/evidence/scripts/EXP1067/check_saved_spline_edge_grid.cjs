'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const G=require(reader+'/src/geom/eval');
const codec={inflateRaw:zip.inflateRawSync,inflate:zip.inflateSync};
const {hash,filtered}=require('../EXP1063/body_fingerprints.cjs');
const want=new Set(['82981f2a','316fc38a']);
const found=new Map();
const {edgePath}=require(reader+'/src/brep/volume');
const {dist,add,mul,curvePoint,curveProject,TAU}=G;
const {boundary,inspect}=require('./finite_trim_boundaries.cjs')(G,edgePath);
function compareUniformSplineStations(raw,M,d,code,h){
 const rows=[];
 for(const [planeId,edgeId]of [[2074,640],[2782,1027]]){
  const plane=M.faces.find(f=>f.id===planeId),edge=M.edges.get(edgeId);
  const f=M.faces.find(n=>n.surface.type==='bspline'&&n.loops.some(l=>l.coedges.some(c=>c.edge===edgeId)));
  const S=f.surface,path=edgePath(edge,M.vertices),a=curvePoint(path.c,path.t0),b=curvePoint(path.c,path.t1);
  const v=G.sub(b,a),l2=G.dot(v,v),ends=[a,b].map(p=>G.bsplineProject(S,p));
  if(ends.some(e=>e.d>1e-9))throw Error('edge not on chart');
  const U=Math.abs(ends[0].u-ends[1].u),V=Math.abs(ends[0].v-ends[1].v);
  const varying=U>V?'u':'v',fixed=varying==='u'?'v':'u';
  if(Math.abs(ends[0][fixed]-ends[1][fixed])>1e-9)throw Error('trim varies on both axes');
  const knots=varying==='u'?S.ku:S.kv,degree=varying==='u'?S.du:S.dv;
  const lo=knots[degree],hi=knots[knots.length-degree-1],constant=ends[0][fixed];
  const lower=Math.min(...ends.map(e=>e[varying])),upper=Math.max(...ends.map(e=>e[varying]));
  function candidates(count,whole){
   const left=whole?lo:lower,right=whole?hi:upper;
   const out=[];
   for(let i=1;i<count;i++){
    const n=left+i*(right-left)/count;
    if(n<=lower+1e-9||n>=upper-1e-9)continue;
    const q=G.surfaceEval(S,varying==='u'?n:constant,varying==='v'?n:constant).p;
    const t=G.dot(G.sub(q,a),v)/l2;
    if(!(t>0&&t<1)||dist(G.add(a,G.mul(v,t)),q)>20e-9)throw Error('station not on finite trim');
    out.push({i,t,p:q});
   }
   return out;
  }
  const planeCandidates=d.faces.map(f=>({f,b:boundary(f)})).filter(({f,b})=>{
   if(!f.vertices.length)return false;
   if(Math.abs(G.surfaceDistance(plane.surface,Array.from(f.vertices.slice(0,3))).d)>20e-9)return false;
   const w=inspect(plane,M,b);
   return w&&w.boundaryToTrimMetres<=20e-9&&w.trimEndpointsToBoundaryMetres<=20e-9;
  });
  if(planeCandidates.length!==1)throw Error('plane assignment');
  const actual=planeCandidates[0].b.points.flatMap(p=>{
   const t=G.dot(G.sub(p,a),v)/l2;
   return (t>1e-5&&t<1-1e-5&&dist(p,G.add(a,G.mul(v,t)))<=20e-9)?[{p,t}]:[];
  }).sort((a,b)=>a.t-b.t);
  function check(plan){
   const rounded=q=>q.map(Math.fround);
   let positions=0,signedBits=0,error=0;
   for(const q of plan){
    const best=actual.map(d=>[dist(q.p,d.p),d]).sort((a,b)=>a[0]-b[0])[0];
    if(!best||best[0]>20e-9)continue;
    positions++;
    error=Math.max(error,best[0]);
    if(rounded(q.p).every((v,j)=>Object.is(v,best[1].p[j])))signedBits++;
   }
   return {predicted:plan.length,at:plan.map(x=>[x.i,x.t]),compared:actual.length,
    positions,signedBits,maxError:positions?error:null};
  }
  const corners=plane.loops[0].coedges.map(c=>{
   const e=M.edges.get(c.edge);return M.vertices.get(e.v[c.sense?0:1]).p;
  });
  const k=plane.loops[0].coedges.findIndex(c=>c.edge===edgeId),k1=(k+1)%4;
  const grid=candidates(8,true).sort((x,y)=>dist(corners[k],x.p)-dist(corners[k],y.p));
  const vertices=[...corners,...grid.map(x=>x.p)];
  const f0=planeCandidates[0].f;
  const obs=[];
  let allBits=true;
  for(let i=0;i<f0.triangleIndices.length;i+=3){
   const t=Array.from(f0.triangleIndices.subarray(i,i+3),j=>{
    const p=Array.from(f0.vertices.slice(j*3,j*3+3));
    const score=vertices.map((v,id)=>[dist(p,v),id]).sort((a,b)=>a[0]-b[0]);
    if(score[0][0]>20e-9)throw Error('triangle does not use a native or grid point');
    allBits&&=vertices[score[0][1]].map(Math.fround).every((v,j)=>Object.is(v,p[j]));
    return score[0][1];
   });obs.push(t);
  }
  const base=[[2,3,1],[1,3,0]];
  let pred=[];
  for(const tri of base){
   let at=-1;
   for(let j=0;j<3;j++)if((tri[j]===k&&tri[(j+1)%3]===k1)||(tri[j]===k1&&tri[(j+1)%3]===k))at=j;
   if(at<0){pred.push(tri);continue;}
   let p=tri[at],q=tri[(at+1)%3],w=tri[(at+2)%3];
   const along=[p,...(p===k?[4,5]:[5,4]),q];
   for(let j=0;j+1<along.length;j++)pred.push([along[j],along[j+1],w]);
  }
  const canon=t=>t.map((_,i)=>t.slice(i).concat(t.slice(0,i)).join(',')).sort()[0];
  const matched=obs.map(canon).sort().join('/')===pred.map(canon).sort().join('/');
  const legacyStrip=f0.stripLengths??[];
  const boundaryPath=Array.from({length:4},(_,i)=>i===k?[i,4,5]:[i]).flat();
  const side=G.cross(plane.surface.n,plane.surface.x);
  const uv=vertices.map(v=>{
   const q=G.sub(v,corners[0]);
   return [G.dot(q,plane.surface.x),G.dot(q,side)];
  });
  function signed([a,b,c]){
   const [p,q,r]=[uv[a],uv[b],uv[c]];
   return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);
  }
  const sign=Math.sign(signed([0,1,2]));
  function carve(q){
   if(q.length<3)return [[]];
   const [, ...rest]=q,sets=[];
   for(let i=1;i<q.length-1;i++){
    const f=[q[0],q[i],q.at(-1)];
    if(sign*signed(f)<=1e-18)continue;
    const left=carve(q.slice(0,i+1)),right=carve(q.slice(i));
    for(const a of left)for(const b of right)sets.push([f,...a,...b]);
   }
   return sets;
  }
  const sets=carve(boundaryPath);
  const det=(a,b,c,d)=>a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0]);
  const power=(f,j)=>{
   const p=uv[j];
   const r=f.map(i=>{const t=uv[i].map((x,k)=>x-p[k]);return [...t,t[0]*t[0]+t[1]*t[1]];});
   const scale=Math.max(...r.map(x=>Math.hypot(...x.slice(0,2))));
   return sign*det(...r)/(scale**4);
  };
  const oriented=t=>t.map(canon).sort().join('/');
  const dl=sets.filter(set=>set.every(f=>uv.every((_,j)=>f.includes(j)||power(f,j)<=1e-10)));
  const normals=(()=>{
   const N=plane.sameSense?plane.surface.n:plane.surface.n.map(v=>-v);
   if(!f0.normals?.length)return null;
   return Array.from(f0.normals).every((v,i)=>Object.is(v,Math.fround(N[i%3])));
  })();
  const triangles={obs,pred,matched,exactOrder:obs.map(t=>t.join()).join('/')===pred.map(t=>t.join()).join('/'),
                   allBits,legacyStrip,refinedEdge:[k,k1],
                   possibleConnectivity:sets.length,delaunayConnectivity:dl.length,
                   savedDelaunay:dl.some(p=>oriented(p)===oriented(obs)),exactNormalBits:normals};
  rows.push({file:h,code,plane:planeId,edge:edgeId,splineNeighbor:f.id,axis:varying,
   triangles,grid8:check(candidates(8,true)),grid7:check(candidates(7,true)),grid9:check(candidates(9,true)),
   trimGrid8:check(candidates(8,false))});
 }
 return rows;
}
for(const root of roots)for(const n of (fs.statSync(root).isFile()?[path.basename(root)]:fs.readdirSync(root,{recursive:true}).sort())){
 if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(fs.statSync(root).isFile()?root:path.join(root,n)),h=hash(raw),k=h.slice(0,8);
 if(!want.has(k)||found.has(k))continue;
 const all=P.streams(raw,codec),N=filtered(all),hist=H.saved(Object.keys(N),k=>N[k]);
 const p=P.extractPrimary(raw,N,codec),c=P.assemble(N,p.name,codec,{});
 found.set(k,compareUniformSplineStations(raw,build(c.parsed),D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),hist.version??hist.history.at(-1)?.version??0,h));
}
if(found.size!==2)throw Error('missing matched fixtures');
console.log(JSON.stringify([...found.values()].flat().sort((a,b)=>a.code-b.code||a.edge-b.edge),null,1));
