'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,planA,planB,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const G=require(reader+'/src/geom/eval');
const codec={inflateRaw:zip.inflateRawSync,inflate:zip.inflateSync};
const {hash,filtered}=require('../EXP1063/body_fingerprints.cjs');
const want=new Set([planA,planB].flatMap(p=>JSON.parse(fs.readFileSync(p)).successes.map(r=>r.file.slice(0,8))));
const found=new Map();
const {edgePath}=require(reader+'/src/brep/volume');
const {dist,add,mul,curvePoint,curveProject,TAU}=G;
const {boundary,inspect}=require('../EXP1067/finite_trim_boundaries.cjs')(G,edgePath);
function compareUniformSplineStations(raw,M,d,code,h){
 const rows=[],excluded={};
 const note=k=>excluded[k]=(excluded[k]??0)+1;
 const options=[];
 const saved=d.faces.map(f=>({f,b:boundary(f)}));
 const adjacent=new Map();
 for(const f of M.faces)
  for(const l of f.loops)for(const c of l.coedges){
   if(!adjacent.has(c.edge))adjacent.set(c.edge,new Set());
   adjacent.get(c.edge).add(f);
  }
 for(const [edge,ff]of adjacent){
  const planes=[...ff].filter(f=>f.surface.type==='plane'),splines=[...ff].filter(f=>f.surface.type==='bspline');
  const kind=M.edges.get(edge)?.curve;
  if(planes.length===1&&splines.length===1&&['line'].includes(kind?.type==='trimmed'?kind.basis?.type:kind?.type))
   options.push([planes[0].id,edge]);
 }
 for(const [planeId,edgeId]of options){
  const plane=M.faces.find(f=>f.id===planeId),edge=M.edges.get(edgeId);
  const f=M.faces.find(n=>n.surface.type==='bspline'&&n.loops.some(l=>l.coedges.some(c=>c.edge===edgeId)));
  const S=f.surface,path=edgePath(edge,M.vertices),a=curvePoint(path.c,path.t0),b=curvePoint(path.c,path.t1);
  const v=G.sub(b,a),l2=G.dot(v,v),ends=[a,b].map(p=>G.bsplineProject(S,p));
  if(ends.some(e=>e.d>1e-9)){note('edgeNotOnChart');continue;}
  const U=Math.abs(ends[0].u-ends[1].u),V=Math.abs(ends[0].v-ends[1].v);
  const varying=U>V?'u':'v',fixed=varying==='u'?'v':'u';
  const mid=G.bsplineProject(S,G.add(a,G.mul(v,.5)));
  if(Math.abs(ends[0][fixed]-ends[1][fixed])>1e-9||Math.abs(ends[0][fixed]-mid[fixed])>1e-9||mid.d>1e-9){
   note('nonIsoTrim');continue;
  }
  const knots=varying==='u'?S.ku:S.kv,degree=varying==='u'?S.du:S.dv;
  const lo=knots[degree],hi=knots[knots.length-degree-1],constant=ends[0][fixed];
  const lower=Math.min(...ends.map(e=>e[varying])),upper=Math.max(...ends.map(e=>e[varying]));
  const fullNormals=Array.from({length:17},(_,j)=>{
   const moving=lo+(hi-lo)*j/16;
   const eval0=G.surfaceEval(S,varying==='u'?moving:constant,varying==='v'?moving:constant);
   return G.unit(G.cross(eval0.du,eval0.dv));
  });
  const turn=Math.max(...fullNormals.flatMap((p,i)=>fullNormals.slice(i+1).map(q=>
   Math.atan2(G.norm(G.cross(p,q)),G.dot(p,q)))));

  function candidates(count,whole){
   const left=whole?lo:lower,right=whole?hi:upper;
   const out=[];
   for(let i=1;i<count;i++){
    const n=left+i*(right-left)/count;
    if(n<=lower+1e-9||n>=upper-1e-9)continue;
    const q=G.surfaceEval(S,varying==='u'?n:constant,varying==='v'?n:constant).p;
    const t=G.dot(G.sub(q,a),v)/l2;
    if(!(t>0&&t<1)||dist(G.add(a,G.mul(v,t)),q)>20e-9)continue;
    out.push({i,t,p:q});
   }
   return out;
  }
  const planeCandidates=saved.filter(({f,b})=>{
   if(!f.vertices.length)return false;
   if(Math.abs(G.surfaceDistance(plane.surface,Array.from(f.vertices.slice(0,3))).d)>20e-9)return false;
   const w=inspect(plane,M,b);
   return w&&w.boundaryToTrimMetres<=20e-9&&w.trimEndpointsToBoundaryMetres<=20e-9;
  });
  if(planeCandidates.length!==1){note(planeCandidates.length?'ambiguousPlane':'unmatchedPlane');continue;}
  let roundedEndpointAliases=0;
  const actual=planeCandidates[0].b.points.flatMap(p=>{
   const t=G.dot(G.sub(p,a),v)/l2;
   if(!(t>1e-5&&t<1-1e-5&&dist(p,G.add(a,G.mul(v,t)))<=20e-9))return [];
   if([a,b].some(q=>q.every((x,k)=>Object.is(Math.fround(x),p[k])))){
    roundedEndpointAliases++;return [];
   }
   return [{p,t}];
  }).sort((a,b)=>a.t-b.t);
  function check(plan){
   const rounded=q=>q.map(Math.fround);
   let positions=0,signedBits=0,error=0,maxNonExactError=0,projectedBits=0;
   for(const q of plan){
    const best=actual.map(d=>[dist(q.p,d.p),d]).sort((a,b)=>a[0]-b[0])[0];
    if(!best||best[0]>20e-9)continue;
    positions++;
    error=Math.max(error,best[0]);
    if(rounded(q.p).every((v,j)=>Object.is(v,best[1].p[j])))signedBits++;
    else maxNonExactError=Math.max(maxNonExactError,best[0]);
    if(rounded(G.add(a,G.mul(v,q.t))).every((x,j)=>Object.is(x,best[1].p[j])))projectedBits++;
   }
   return {predicted:plan.length,at:plan.map(x=>[x.i,x.t]),compared:actual.length,
    positions,signedBits,projectedBits,maxNonExactError,maxError:positions?error:null};
  }
  const ordinary=knots.slice(degree,-degree).filter((p,i,A)=>p>lower+1e-9&&p<upper-1e-9&&A.indexOf(p)===i)
   .map((n,i)=>{const q=G.surfaceEval(S,varying==='u'?n:constant,varying==='v'?n:constant).p;
      return {i,t:G.dot(G.sub(q,a),v)/l2,p:q};});
  function union(A,B){
   const rows=new Map();
   for(const r of [...A,...B])rows.set(r.p.map(v=>Object.is(Math.fround(v),-0)?'-0':String(Math.fround(v))).join(','),r);
   return [...rows.values()];
  }
  rows.push({file:h,code,plane:planeId,edge:edgeId,splineNeighbor:f.id,axis:varying,fullChartNormalTurnRadians:turn,trimDomainFraction:(upper-lower)/(hi-lo),roundedEndpointAliases,
   actualFractions:actual.map(p=>p.t),grid8:check(candidates(8,true)),grid16:check(candidates(16,true)),grid32:check(candidates(32,true)),grid64:check(candidates(64,true)),ordinaryKnotSites:check(ordinary),grid16AndKnots:check(union(candidates(16,true),ordinary)),grid32AndKnots:check(union(candidates(32,true),ordinary)),grid7:check(candidates(7,true)),grid9:check(candidates(9,true)),
   trimGrid8:check(candidates(8,false))});
 }
 return {file:h,code,nativeOptions:options.length,excluded,rows};
}
for(const root of roots)for(const n of (fs.statSync(root).isFile()?[path.basename(root)]:fs.readdirSync(root,{recursive:true}).sort())){
 if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(fs.statSync(root).isFile()?root:path.join(root,n)),h=hash(raw),k=h.slice(0,8);
 if(!want.has(k)||found.has(k))continue;
 const all=P.streams(raw,codec),N=filtered(all),hist=H.saved(Object.keys(N),k=>N[k]);
 const p=P.extractPrimary(raw,N,codec),c=P.assemble(N,p.name,codec,{});
 found.set(k,compareUniformSplineStations(raw,build(c.parsed),D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),hist.version??hist.history.at(-1)?.version??0,h));
}
if(found.size!==want.size)throw Error('missing matched fixtures');
console.log(JSON.stringify([...found.values()].sort((a,b)=>a.code-b.code||a.file.localeCompare(b.file)),null,1));
