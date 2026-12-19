'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,triangles,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const cases=new Set(JSON.parse(fs.readFileSync(triangles,'utf8')).files.filter(r=>r.nativeTriangles>0).map(r=>r.h));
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
function triangleCycle(m,f){
 const L=f.loops[0];
 if(L.coedges.length!==3)return null;
 const E=L.coedges.map(c=>{
  const e=m.edges.get(c.edge);
  if(!e||e.curve.type!=='line'||e.v?.length!==2)return null;
  return c.sense?e.v:[e.v[1],e.v[0]];
 });
 if(E.some(x=>!x)||E.some((e,i)=>e[1]!==E[(i+1)%3][0]))return null;
 const ids=E.map(r=>r[0]);
 if(new Set(ids).size!==3)return null;
 const v=ids.map(i=>m.vertices.get(i).p);
 if(G.norm(G.cross(G.sub(v[1],v[0]),G.sub(v[2],v[0])))<=1e-18)return null;
 return {family:'triangle',points:v,triangles:[[1,2,0]]};
}
function nativeTriangles(m,f){
 if(f.surface.type!=='plane')return null;
 if(f.loops.length===1){
  if(f.loops[0].coedges.length===3)return triangleCycle(m,f);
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

function check(raw,h,group){
 if(!cases.has(h.slice(0,8)))return;
 const all=P.streams(raw,codec);
 const src=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const pick=P.extractPrimary(raw,src,codec);
 const parsed=P.assemble(src,pick.name,codec,{}).parsed,model=build(parsed),expected=produce(model);
 bump('triangleContainingParts');
 const ids=linkOrder(parsed,model),E=new Map(expected.map(f=>[f.face,f])),chain=ids?.map(id=>E.get(id));
 const generated=chain?.every(a=>a?.ordered)?positionPayload(chain):null;
 bump('closedSupportedShell',+Boolean(generated));
 const hist=H.saved(Object.keys(src),k=>src[k]),code=hist.version??hist.history.at(-1)?.version??0;
 const disp=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate).faces,observed=[];
 for(const t of disp){
  const V=[...t.triangleIndices].map(i=>Array.from(t.vertices.slice(i*3,i*3+3)));
  observed.push({ordered:V.map(cornerKey),positions:V.map(positionKey),
                 lookup:[...new Set(V.map(positionKey))].sort().join('/')});
 }
 const wanted=positionPayload(observed),by=new Map();
 for(const [i,t]of expected.entries()){
  if(!t.lookup)continue;
  if(!by.has(t.lookup))by.set(t.lookup,[]);
  by.get(t.lookup).push(i);
 }
 const results=observed.map((o,index)=>{
  const matches=by.get(o.lookup)??[];
  if(matches.length!==1)return {index,sources:matches,triangles:o.ordered.length/3};
  const i=matches[0],t=expected[i];
  return {index,sourceIndex:i,face:t.face,family:t.family,triangles:o.ordered.length/3,
          positions:t.positions.join('/')===o.positions.join('/'),
          exact:t.ordered.join('/')===o.ordered.join('/')};
 });
 bump('wholeExact',+(generated!==null&&generated.equals(wanted)));
 reports.push({file:h,group,code,nativeFaces:expected.length,displayFaces:observed.length,
               nativeTriangleFaces:expected.filter(r=>r.family==='triangle').length,nativeQuadFaces:expected.filter(r=>r.family==='quad').length,nativeRimFaces:expected.filter(r=>r.family==='rim').length,
               unsupported:expected.filter(x=>!x.ordered).map(x=>x.face),
               sameFaceOrder:observed.length===expected.length&&results.every(r=>r.index===r.sourceIndex),
               nativeLinkedOrder:ids??null,
               fullOrderedDisplayPositions:generated?generated.equals(wanted):null,
               generatedBytes:generated?.length??null,observedBytes:wanted.length,
               generatedSha:generated?createHash('sha256').update(generated).digest('hex'):null,
               observedSha:createHash('sha256').update(wanted).digest('hex'),
               exactRows:results.filter(r=>r.exact).length,positionsRows:results.filter(r=>r.positions).length,results});
}
for(const [j,root]of roots.entries())for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(raw).digest('hex');
 if(seen.has(h))continue;seen.add(h);
 if(cases.has(h.slice(0,8)))try{check(raw,h,j);}catch{bump('nativeFailure');}
}
console.log(JSON.stringify({counts,reports:reports.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)},null,1));
