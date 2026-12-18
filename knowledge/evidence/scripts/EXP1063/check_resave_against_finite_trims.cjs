'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const G=require(reader+'/src/geom/eval');
const codec={inflateRaw:zip.inflateRawSync,inflate:zip.inflateSync};
const {hash,ser,filtered,geometric,geometryWithoutIds,meshes}=require('./body_fingerprints.cjs');
const want=new Set(['82981f2a','316fc38a']);
const found=new Map();
const {edgePath}=require(reader+'/src/brep/volume');
const {dist,add,mul,curvePoint,curveProject,TAU}=G;
const pointKey=p=>p.map(x=>x||0).join(',');
function boundary(f){
 const edges=new Map(), points=new Map();
 for(let j=0;j<f.vertexCount;j++){
  const v=Array.from(f.vertices.slice(3*j,3*j+3));points.set(pointKey(v),v);
 }
 for(let j=0;j<f.triangleIndices.length;j+=3){
  const ids=Array.from(f.triangleIndices.slice(j,j+3),i=>pointKey(Array.from(f.vertices.slice(3*i,3*i+3))));
  if(new Set(ids).size!==3)continue;
  for(let k=0;k<3;k++){
   const pair=[ids[k],ids[(k+1)%3]].sort();const h=pair.join('/');
   if(!edges.has(h))edges.set(h,{pair,n:0}); edges.get(h).n++;
  }
 }
 const out=[...edges.values()].filter(q=>q.n===1).map(q=>q.pair);
 return {edges:out.length,points:[...new Set(out.flat())].map(s=>points.get(s))};
}
function distance(c,t0,t1,p){
 let pr=curveProject(c,p).t;
 const L=Math.min(t0,t1),R=Math.max(t0,t1);
 if(c.type==='circle'||c.type==='ellipse'){
  while(pr<L)pr+=TAU;while(pr>R&&pr-TAU>=L)pr-=TAU;
 }
 pr=Math.min(R,Math.max(L,pr));
 return dist(p,curvePoint(c,pr));
}

function inspect(f,m,b){
 let supported=true;
 const E=[],ends=[];
 for(const L of f.loops){
  for(const co of L.coedges){
   const e=m.edges.get(co.edge);
   if(!['line','circle','ellipse'].includes(e?.curve?.type==='trimmed'?e.curve.basis?.type:e?.curve?.type)){supported=false;continue;}
   const o=edgePath(e,m.vertices);
   if(!['line','circle','ellipse'].includes(o.c.type)){supported=false;continue;}
   E.push(o);
   if(e.v)for(const v of e.v)ends.push(m.vertices.get(v).p);
  }
 }
 if(!supported||!E.length||!b.points.length)return null;
 const toCurves=points=>Math.max(...points.map(p=>Math.min(...E.map(x=>distance(x.c,x.t0,x.t1,p)))));
 const residual=toCurves(b.points);
 const endpoints=ends.length?Math.max(...ends.map(p=>Math.min(...b.points.map(v=>dist(v,p))))):null;
 const shifted=f.surface.type==='plane'?toCurves(b.points.map(p=>add(p,mul(f.surface.x,1e-6)))):null;
 return {face:f.id,loops:f.loops.map(l=>l.coedges.length),boundaryVertices:b.points.length,
         boundaryToTrimMetres:residual,trimEndpointsToBoundaryMetres:endpoints,shiftedBoundaryMetres:shifted};
}
function boundaryMetrics(display,face,M,savedFaces){
 const B=boundary(display),ends=face.loops.flatMap(l=>l.coedges.flatMap(c=>
  (M.edges.get(c.edge).v??[]).map(v=>M.vertices.get(v)?.p).filter(Boolean)));
 const own=[...new Map(ends.map(p=>[pointKey(p),p])).values()];
 const extras=[];
 const outside=B.points.filter(p=>!own.some(q=>dist(p,q)<=20e-9));
 const match=B.points.length-outside.length;
 for(const p of outside){
  const hits=[];
  for(const l of face.loops)for(const co of l.coedges){
   const edge=M.edges.get(co.edge);
   if(!['line','circle','ellipse'].includes(edge?.curve?.type==='trimmed'?edge.curve.basis?.type:edge?.curve?.type))continue;
   const span=edgePath(edge,M.vertices);
   const a=curvePoint(span.c,span.t0),b=curvePoint(span.c,span.t1);
   const d=G.sub(b,a),from=G.sub(p,a);
   const t=G.dot(from,d)/G.dot(d,d);
   const residual=distance(span.c,span.t0,span.t1,p);
   if(t>0&&t<1&&residual<=20e-9){
    const expected=M.faces.filter(f=>f.id!==face.id&&f.loops.some(l=>l.coedges.some(c=>c.edge===edge.id))).map(f=>f.id);
    hits.push({edge:edge.id,curve:span.c.type,chordFraction:t,residual,neighborFaces:expected});
   }
  }
  const visibleElsewhere=savedFaces.filter(f=>{
   if(f===display)return false;
   for(let i=0;i<f.vertices.length;i+=3){
    if(p.every((v,k)=>Object.is(v,f.vertices[i+k])))return true;
   }
   return false;
  }).length;
  extras.push({hits,visibleElsewhere});
 }

 let area=0,flat=0;
 for(let i=0;i<display.triangleIndices.length;i+=3){
  const [a,b,c]=Array.from(display.triangleIndices.subarray(i,i+3),j=>Array.from(display.vertices.slice(j*3,j*3+3)));
  const A=G.norm(G.cross(G.sub(b,a),G.sub(c,a)));
  area+=A/2;
  flat+=A<=1e-18;
 }
 return {savedBoundaryVertices:B.points.length,nativeCornerVertices:own.length,matchedCorners:match,
         twoAreaBelowCutoff:flat,area:area,finiteTrim:inspect(face,M,B),extras,
         nativeDirectedLoopSHA:hash(ser(face.loops.map(l=>l.coedges.map(co=>{
          const edge=M.edges.get(co.edge);return [co.sense,edge.v?.map(id=>M.vertices.get(id)?.p),edge.curve];
         }))))};
}
function check(raw,h,M,d,code) {
 const shapes=geometryWithoutIds(M,true),canonical=new Map(),rawIds=new Map(),accepted=new Map(),reject={};
 function rejectOne(k){reject[k]=(reject[k]??0)+1;}
 function add(index,k,v){if(!index.has(k))index.set(k,[]);index.get(k).push(v);}
 for(const f of M.faces){
  add(rawIds,f.displayId,f);add(canonical,shapes.get(f.id),f);
 }
 for(const f of d.faces){
  const key=f.metadata?.rawId,F=rawIds.get(key);
  const types=['plane','cylinder','cone','sphere','torus'];
  let N;
  if(F?.length===1)N=F[0];
  else{
   if(!f.vertices.length){rejectOne('emptySavedFace');continue;}
   const a=Array.from(f.vertices.slice(0,3)),z=Array.from(f.vertices.slice(-3));
   const B=boundary(f),matches=[];
   for(const face of M.faces){
    if(!types.includes(face.surface.type))continue;
    if([a,z].some(p=>Math.abs(G.surfaceDistance(face.surface,p).d)>1e-6))continue;
    const w=inspect(face,M,B);
    if(w&&w.boundaryToTrimMetres<=1e-6&&(w.trimEndpointsToBoundaryMetres===null||w.trimEndpointsToBoundaryMetres<=1e-6))matches.push(face);
   }
   if(matches.length!==1){rejectOne(matches.length?'ambiguousTrim':'noAdmittedTrim');continue;}
   N=matches[0];
  }
  const shape=shapes.get(N.id);
  if(!types.includes(N.surface.type)){rejectOne('outsideAnalyticScope');continue;}
  if(canonical.get(shape).length!==1){rejectOne('ambiguousNativeGeometry');continue;}
  let error=0;
  try{
   for(let i=0;i<f.vertices.length;i+=3){
    const p=Array.from(f.vertices.slice(i,i+3));
    const q=Math.abs(G.surfaceDistance(N.surface,p).d);
    if(!Number.isFinite(q))throw Error('surface');
    error=Math.max(error,q);
   }
  }catch(e){rejectOne('unsupportedSurface');continue;}
  if(error>1e-6){rejectOne('supportError');continue;}
  add(accepted,shape,{...meshes({faces:[f]}),id:N.id,tag:key,error,type:N.surface.type,
   ...(N.id===2782||N.id===2074?{boundaryMetrics:boundaryMetrics(f,N,M,d.faces)}:{})});
 }
 return {h,code,canonical,accepted,reject,nativeFaces:M.faces.length,display:meshes(d)};
}
for(const root of roots)for(const n of (fs.statSync(root).isFile()?[path.basename(root)]:fs.readdirSync(root,{recursive:true}).sort())){
 if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(fs.statSync(root).isFile()?root:path.join(root,n)),h=hash(raw),k=h.slice(0,8);
 if(!want.has(k)||found.has(k))continue;
 const all=P.streams(raw,codec),N=filtered(all),hist=H.saved(Object.keys(N),k=>N[k]);
 const p=P.extractPrimary(raw,N,codec),c=P.assemble(N,p.name,codec,{});
 found.set(k,check(raw,h,build(c.parsed),D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),hist.version??hist.history.at(-1)?.version??0));
}
if(found.size!==2)throw Error('missing matched fixtures');
const [A,B]=[...found.values()].sort((a,b)=>a.code-b.code);
const common=[...A.canonical].filter(([h,v])=>v.length===1&&B.canonical.get(h)?.length===1);
const rows=[];
for(const [h]of common){
 if(A.accepted.get(h)?.length!==1||B.accepted.get(h)?.length!==1)continue;
 rows.push([h,...[A,B].map(s=>s.accepted.get(h)[0])]);
}
const metrics={commonNativeUnique:common.length,commonGeometryMatches:rows.length,
 countsDiffer:rows.filter(([,x,y])=>x.triangles!==y.triangles).length,
 orientedSetsDiffer:rows.filter(([,x,y])=>x.orientedSet!==y.orientedSet).length,
 sequenceDiffers:rows.filter(([,x,y])=>x.sequence!==y.sequence).length,
 sumTriangles:rows.reduce(([x,y],[,a,b])=>[x+a.triangles,y+b.triangles],[0,0])};
console.log(JSON.stringify({summary:metrics,files:[A,B].map(({h,code,reject,nativeFaces,display})=>({h,code,reject,nativeFaces,display})),rows},null,1));
