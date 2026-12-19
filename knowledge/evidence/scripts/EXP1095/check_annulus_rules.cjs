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
 const centroid=L=>G.mul(L.reduce((s,x)=>G.add(s,x),[0,0,0]),1/L.length);
 const X=f.surface.x,Y=G.cross(f.surface.n,X);
 const local=a=>[G.dot(a,X),G.dot(a,Y)];
 const score=(opts,j)=>opts.map((q,i)=>[i,q]).sort((a,b)=>{for(const v of j){
  const k=Math.abs(v)-1,delta=(a[1][k]-b[1][k])*Math.sign(v);
  if(Math.abs(delta)>1e-12)return delta;}return a[0]-b[0];})[0][0];
 const orderOptions={};
 for(const [nm,vals]of [['I-world',I0],['O-world',O],['I-local',I0.map(local)],['O-local',O.map(local)]]){
  for(const order of (vals[0].length===3?[[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]:[[1,2],[2,1]]))
   for(const s of [1,-1])for(const t of [1,-1])orderOptions[nm+':'+[order[0]*s,...order.slice(1).map(v=>v*t)].join(',')]
    =score(vals,[order[0]*s,...order.slice(1).map(v=>v*t)]);
 }
 orderOptions.innerFirst=pairs[0];orderOptions.outerFirst=0;
 orderOptions.innerOpposite=(pairs[0]+2)%4;orderOptions.outerOpposite=2;
 const C=[centroid(O),centroid(I0),G.mul(G.add(centroid(O),centroid(I0)),0.5)];
 const signedAngles=C.map((c,j)=>{
  const angles=O.map((v,i)=>{
   const k=(i+1)%4,a=G.unit(G.sub(O[k],c)),b=G.unit(G.sub(I0[k],c));
   return Math.atan2(oldSign*G.dot(n,G.cross(a,b)),G.dot(a,b));
  });
  return angles;
 });
 const signedAngleMasks=signedAngles.map(v=>v.reduce((m,a,i)=>m|((a<=1e-10?1:0)<<i),0));
 const signedAngleInverse=signedAngles.map(v=>v.reduce((m,a,i)=>m|((a>= -1e-10?1:0)<<i),0));
 const smaller=direction.reduce((m,a,i)=>m|((a<=1e-12?1:0)<<i),0);
 const larger=direction.reduce((m,a,i)=>m|((a>=-1e-12?1:0)<<i),0);
 return {face:f.id,cands,points,n,orderOptions,signedAngleMasks,signedAngleInverse,smaller,larger,sameSense:f.sameSense,innerShift:pairs[0],innerDirection:pairs[1]===(pairs[0]+1)%4,
         modelKey:points.map(key).sort().join('/'),direction};
}
function check(raw,h,group){
 const all=P.streams(raw,codec);
 const src=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const pick=P.extractPrimary(raw,src,codec);
 const model=build(P.assemble(src,pick.name,codec,{}).parsed), R=model.faces.map(f=>ring(model,f)).filter(Boolean);
 bump('geometryRings',R.length);
 if(!R.length)return;
 const hist=H.saved(Object.keys(src),k=>src[k]),code=hist.version??hist.history.at(-1)?.version??0;
 const index=new Map();
 for(const r of R){
  if(!index.has(r.modelKey))index.set(r.modelKey,[]);
  index.get(r.modelKey).push(r);
 }
 for(const t of D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate).faces){
  const N=t.triangleIndices.length/3;
  if(N<8||N>24)continue;
  const xyz=Array.from({length:t.vertexCount},(_,i)=>Array.from(t.vertices.slice(i*3,i*3+3)));
  const K=[...new Set([...t.triangleIndices].map(i=>key(xyz[i])))].sort();
  if(K.length!==8)continue;
  const found=index.get(K.join('/'))??[];
  if(found.length!==1){bump(found.length?'ambiguous':'unmatchedDisplay');continue;}
  const r=found[0],X=new Map(r.points.map((a,i)=>[key(a),i])),ids=[...t.triangleIndices].map(i=>X.get(key(xyz[i])));
  const tris=Array.from({length:N},(_,i)=>ids.slice(i*3,i*3+3)),actual=signature(tris);
  const mask=r.cands.indexOf(actual);
  const opposite=tris.some(([a,b,c])=>G.dot(r.n,G.cross(G.sub(r.points[b],r.points[a]),G.sub(r.points[c],r.points[a])))<=0);
  const exact=Array.from(t.triangleIndices).every((id,i)=>xyz[id].every((v,j)=>Object.is(Math.fround(r.points[ids[i]][j]),v)));
  reports.push({file:h,group,code,face:r.face,triangles:N,mask,exact,opposite,order:tris,
                innerShift:r.innerShift,innerDirection:r.innerDirection,sourcePredictions:{start:r.orderOptions,angleMasks:r.signedAngleMasks,angleInverse:r.signedAngleInverse,shorter:r.smaller,longer:r.larger,sameSense:r.sameSense},
                strips:t.stripLengths,rawStrip:xyz.map(v=>X.get(key(v))),
                shorter:r.direction.map(x=>Math.abs(x)<=1e-12?null:Number(x<0))});
 }
}
for(const [j,root]of roots.entries())for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(raw).digest('hex');
 if(seen.has(h))continue;seen.add(h);
 try{check(raw,h,j);}catch(e){bump('readError');}
}
console.log(JSON.stringify({counts,reports:reports.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)},null,1));
