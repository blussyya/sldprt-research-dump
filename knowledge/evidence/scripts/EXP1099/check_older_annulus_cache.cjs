'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history'),{build}=require(reader+'/src/brep/native');
const D=require(reader+'/src/display'),G=require(reader+'/src/geom/eval');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},seen=new Set(),reports=[],counts={};
const T=2e-8,bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
const key=a=>a.map(x=>Math.fround(x)||0).join(',');
const canon=a=>[...a].sort((x,y)=>x-y).join(',');
const signature=a=>a.map(canon).sort().join('/');
function cycle(m,L){
 if(L.coedges.length!==4)return null;
 const E=L.coedges.map(c=>{
  const e=m.edges.get(c.edge);
  if(!e||e.curve.type!=='line'||!e.v)return null;
  return c.sense?e.v:[e.v[1],e.v[0]];
 });
 if(E.some(x=>x===null)||E.some((e,i)=>e[1]!==E[(i+1)%4][0]))return null;
 const V=E.map(x=>x[0]);
 if(new Set(V).size!==4)return null;
 return V.map(v=>m.vertices.get(v).p);
}
function stableTurns(A,n){
 const signs=A.map((a,i)=>G.dot(n,G.cross(G.sub(A[(i+1)%4],a),G.sub(A[(i+2)%4],A[(i+1)%4]))));
 return signs.every(x=>x>1e-18)||signs.every(x=>x< -1e-18);
}
const area=(A,n)=>A.reduce((s,a,i)=>s+G.dot(n,G.cross(a,A[(i+1)%A.length])),0)/2;
function ring(m,f){
 if(f.surface.type!=='plane'||f.loops.length!==2)return null;
 const n=G.mul(f.surface.n,f.sameSense?1:-1),L=f.loops.map(l=>cycle(m,l));
 if(L.some(x=>!x||!stableTurns(x,n)))return null;
 const A=L.sort((a,b)=>Math.abs(area(b,n))-Math.abs(area(a,n)));
 const [O,I]=A,J=O.map(x=>I.map((y,j)=>[G.dist(x,y),j]).sort((a,b)=>a[0]-b[0]));
 if(J.some(x=>x[1][0]-x[0][0]<=T))return null;
 const pairs=J.map(x=>x[0][1]);
 if(new Set(pairs).size!==4)return null;
 const oldSign=Math.sign(area(O,n));
 if(I.some(x=>O.some((u,j)=>oldSign*G.dot(n,G.cross(G.sub(O[(j+1)%4],u),G.sub(x,u)))<=1e-18)))return null;
 if(!pairs.every((v,j)=>v===(pairs[0]+j)%4)&&!pairs.every((v,j)=>v===(pairs[0]-j+4)%4))return null;
 const I0=pairs.map(j=>I[j]),points=[...O,...I0];
 if(new Set(points.map(key)).size!==8)return null;
 const cells=points.slice(0,4).map((v,i)=>{
  const j=(i+1)%4;
  return [[[i,j,i+4],[i+4,j,j+4]],[[i,j,j+4],[i,j+4,i+4]]];
 });
 const cands=Array.from({length:16},(_,mask)=>signature(cells.flatMap((c,i)=>c[(mask>>i)&1])));
 const direction=O.map((v,i)=>G.dist(v,I0[(i+1)%4])-G.dist(O[(i+1)%4],I0[i]));
 return {face:f.id,cands,points,n,innerShift:pairs[0],innerDirection:pairs[1]===(pairs[0]+1)%4,
         modelKey:points.map(key).sort().join('/'),direction};
}
const cases=new Set(['5001239c','12668ec6','158442be','7fa6934e','a6297b96']);
function nativeTriangles(m,f){
 if(f.surface.type!=='plane')return null;
 if(f.loops.length===1){
  const V=cycle(m,f.loops[0]);
  if(!V||!stableTurns(V,f.surface.n))return null;
  return {family:'quad',points:V,triangles:[[2,3,1],[1,3,0]]};
 }
 const A=ring(m,f);
 if(!A||A.innerDirection)return null;
 const segments=[];
 for(let q=0;q<4;q++){
  const i=(A.innerShift+q)%4,j=(i+1)%4;
  segments.push([i+4,i,j+4],[j+4,i,j]);
 }
 return {family:'rim',points:A.points,triangles:segments};
}
const typed=new DataView(new ArrayBuffer(4));
function bits(x){typed.setFloat32(0,x,true);return typed.getUint32(0,true);}
const cornerKey=a=>a.map(bits).join(':'),
 positionKey=a=>a.map(Math.fround).join(':');
function produce(m){
 return m.faces.map(f=>{
  const result=nativeTriangles(m,f);
  if(!result)return {face:f.id};
  const {family,points,triangles}=result;
  const vertices=triangles.flatMap(t=>t.map(i=>points[i]));
  return {face:f.id,family,ordered:vertices.map(cornerKey),positions:vertices.map(positionKey),
          lookup:[...new Set(points.map(positionKey))].sort().join('/')};
 });
}
function linkOrder(parsed,model){
 if(model.bodies.length!==1)return null;
 const shells=model.bodies[0].regions.filter(r=>r.type==='solid').flatMap(r=>r.shells).filter(s=>s.faces.length);
 if(shells.length!==1)return null;
 const lookup=new Map(parsed.nodes.map(n=>[n.index,n])),ids=[],visited=new Set(),allowed=new Set(model.faces.map(f=>f.id));
 let at=lookup.get(shells[0].index)?.values.face;
 while(at&&!visited.has(at)){
  const n=lookup.get(at);
  if(n?.type!==14||!allowed.has(n.values.node_id))return null;
  visited.add(at);ids.push(n.values.node_id);at=n.values.next;
 }
 return !at&&ids.length===allowed.size&&new Set(ids).size===ids.length?ids:null;
}
function positionPayload(faces){
 const values=faces.flatMap(f=>f.ordered),raw=Buffer.alloc(values.length*12);
 for(const [i,key]of values.entries())key.split(':').forEach((v,j)=>raw.writeUInt32LE(Number(v),i*12+j*4));
 return raw;
}


const XT=require(reader+"/src/parasolid/xt");
const target='9e3c80a1', {delta}=require(p.resolve(process.env.SCRIPTS,'EXP659/delta_with_forks.cjs'));
function bounds(U){
 return [0,1,2].map(j=>[Math.min(...U.map(v=>v[j])),Math.max(...U.map(v=>v[j]))]);
}
function summarize(parsed,display,j,state){
 let m;
 try{m=build(parsed);}catch(e){return {section:j,state,buildError:true};}
 const R=m.faces.map(f=>nativeTriangles(m,f)).filter(Boolean),by=new Map();
 if(!R.length)return {section:j,state,faces:m.faces.length,eligible:0};
 const native=[...new Map(R.flatMap(r=>r.points).map(p=>[positionKey(p),p])).values()],draw=[...new Map(display.flat().map(p=>[positionKey(p),p])).values()];
 const D=bounds(draw),N=bounds(native);
 const vector=D.map(([a,b],k)=>0.5*(a+b-N[k][0]-N[k][1]));
 const extents=D.map(([a,b],i)=>(b-a)-(N[i][1]-N[i][0]));
 const scale=D.map(([a,b],k)=>(b-a)/(N[k][1]-N[k][0]));
 const scaled=scale.every(Number.isFinite)?draw.map(p=>Math.min(...native.map(v=>G.dist(p,v.map((x,k)=>D[k][0]+(x-N[k][0])*scale[k]))))):[];
 const distances=A=>A.flatMap((p,i)=>A.slice(i+1).map(q=>G.dist(p,q))).sort((a,b)=>a-b);
 const a=distances(draw),b=distances(native),rigidPairDelta=a.length===b.length?Math.max(...a.map((x,i)=>Math.abs(x-b[i]))):null;
 const sourceKeys=new Set(native.map(positionKey));
 const direct=draw.filter(p=>sourceKeys.has(positionKey(p))).length;
 const dist=draw.map(p=>Math.min(...native.map(v=>G.dist(p,v.map(Math.fround)))));
 const moved=draw.map(p=>Math.min(...native.map(v=>G.dist(p,G.add(v,vector)))));
 const nearCount=dist.filter(x=>x<=T).length,movedCount=moved.filter(x=>x<=T).length;
 for(const f of R){
  const tag=[...new Set(f.points.map(positionKey))].sort().join('/');
  if(!by.has(tag))by.set(tag,[]);
  by.get(tag).push(f);
 }
 const closeFaces=display.map(a=>[...new Set(a.map(positionKey))].sort().join('/')).filter(x=>by.get(x)?.length===1).length;
 return {section:j,state,faces:m.faces.length,eligible:R.length,vertices:native.length,displayVertices:draw.length,
         directVertices:direct,nearCount,movedCount,closeFaces,minDistance:Math.min(...dist),maxDistance:Math.max(...dist),
         movedMaximum:Math.max(...moved),scaledCount:scaled.filter(x=>x<=T).length,scaledMax:scaled.length?Math.max(...scaled):null,diagonalScale:scale,rigidPairDelta,extentDifferences:extents,translationLength:Math.hypot(...vector)};
}
for(const root of roots)for(const path of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(path)||path.split(p.sep).includes('not-a-part'))continue;
 const data=fs.readFileSync(p.join(root,path)),digest=createHash('sha256').update(data).digest('hex');
 if(!digest.startsWith(target))continue;
 const all=P.streams(data,codec),S=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const select=P.extractPrimary(data,S,codec);
 const shown=D.parseSLDPRT(data,codec.inflateRaw,codec.inflate).faces.map(f=>
  [...f.triangleIndices].map(i=>Array.from(f.vertices.slice(i*3,i*3+3))));
 const out=[summarize(P.assemble(S,select.name,codec,{}).parsed,shown,null,'primary')], partitions=Object.keys(S).filter(k=>/Config-\d+-Partition$/i.test(k));
 for(const name of partitions){
 const arr=P.sections(S[name],0,codec).out;
 for(const [j,t]of arr.entries()){
  if(t.kind!=='partition')continue;
  const bytes=Buffer.from(t.body),model=XT.parse(bytes,true);
  if(model.error){out.push({section:j,state:null,parseError:true});continue;}
  out.push(summarize(model,shown,j,null));
  if(arr[j+1]?.kind==='deltas')delta(Buffer.from(arr[j+1].body),{bytes,parsed:model},XT,(g,live)=>
   out.push(summarize({...model,nodes:[...live.values()]},shown,j,g.id)));
 }
 }
 console.log(JSON.stringify({file:digest,displayFaces:shown.length,partitionCount:partitions.length,results:out},null,1));
 process.exit(0);
}
throw Error('fixture not found');
