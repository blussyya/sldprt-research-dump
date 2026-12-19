'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},T=1e-9,A=1e-10;
const q0=JSON.parse(fs.readFileSync(report)).filter(q=>q.type==='Feature'&&q.dims.length===2&&q.dims[0][3]==='D1'&&q.dims[1][3]==='D2');
const wanted=new Map(),out=[];
for(const q of q0){
 const shift=6000<=q.code&&q.code<=9000?4:0;
 const D=q.dims.map((n)=>n[4].find(j=>j[0]===shift)?.[1]??null);
 if(D.some(x=>x===null)||D[0]<=0||Math.abs(D[1]-Math.PI/4)>A)continue;
 wanted.set(q.file,{...q,D,where:q.dims.map(x=>x[2]+shift)});
}
const equal=(a,b)=>Math.abs(a-b)<=T;
const planeDistance=(n,p,x)=>Math.abs(G.dot(n,G.sub(p,x)));
const samePlane=(n,p,q,w)=>G.norm(G.cross(n,q))<=A&&planeDistance(n,p,w)<=T;
const curve=e=>e?.type==='trimmed'?curve(e.basis):e;
const fins=f=>f.loops.flatMap(l=>l.coedges);
const allEdges=f=>new Set(fins(f).map(c=>c.edge));
const fNormal=f=>G.mul(G.unit(f.surface.n),f.sameSense?1:-1);
function attribute(nodes){
 const by=new Map(nodes.map(x=>[x.index,x])),A=new Map(),B=new Map(),F=new Map();
 for(const q of nodes){
  if(q.type!==81)continue;
  const l=by.get(by.get(q.values.definition)?.values.identifier)?.values.string;
  const v=q.values.fields.flatMap(i=>by.get(i)?.type===82?Array.from(by.get(i).values.values):[]);
  if(l==='ATOM_ID_2001'&&v.length===1)A.set(q.values.owner,v[0]);
  if(l==='LAST_BODY_MODIFYING_FEATURE_ID'&&v.length===1)B.set(q.values.owner,v[0]);
  if(l==='FACE_ID_2001'&&v.length>=7){
   if(!F.has(q.values.owner))F.set(q.values.owner,new Set());
   F.get(q.values.owner).add(v[1]);
  }
 }
 return {atom:A,last:B,face:F};
}
function scope(V,owner,atom){
 const meta=attribute(V.nodes),ids=[...meta.last].filter(([j,k])=>(owner===null||k===owner)&&meta.atom.get(j)===atom);
 if(ids.length!==1)return null;
 const [[body,fid]]=ids,m=build(V),faces=m.faces.filter(f=>f.body===body);
 const shared=new Map();
 for(const f of faces)for(const i of allEdges(f)){
  if(!shared.has(i))shared.set(i,[]);
  shared.get(i).push(f);
 }
 return {meta,body,fid,m,faces,shared};
}
function earlier(B,d,alpha){
 const predictions=[];
 for(const [id,F]of B.shared){
  const edge=B.m.edges.get(id);
  if(F.length!==2||!F.every(f=>f.surface.type==='plane')||curve(edge?.curve)?.type!=='line'||
     edge.v?.length!==2||!edge.v.every(i=>B.m.vertices.has(i)))continue;
  const [a,b]=F.map(fNormal);
  if(Math.abs(G.dot(a,b))>A)continue;
  const line=edge.v.map(i=>B.m.vertices.get(i).p);
  if(G.dist(...line)<=T)continue;
  const co=fins(F[0]).find(x=>x.edge===id);
  const edgeTangent=G.mul(G.unit(G.sub(line[1],line[0])),co.sense?1:-1);
  const turn=G.dot(G.cross(a,b),edgeTangent);
  if(Math.abs(turn)<1-A)continue;
  const polarity=turn>0?-1:1;
  const n=(t)=>G.unit(G.add(G.mul(a,Math.cos(t)),G.mul(b,Math.sin(t))));
  const rails=line.flatMap(v=>[G.add(v,G.mul(a,polarity*d)),G.add(v,G.mul(b,polarity*d))]);
  predictions.push({id,F,turn,polarity,rails,normal:n(alpha),at:rails[0],
                   badDepth:G.add(line[0],G.mul(a,polarity*(d+1e-6))),
                   badSign:G.add(line[0],G.mul(a,-polarity*d)),
                   badAngle:n(alpha+1e-5)});
 }
 return predictions;
}
function compare(q,after,before,j,g){
 const a=attribute(after.nodes);
 const entries=[...a.last].filter(([,j])=>j===q.owner);
 if(entries.length!==1)return {missingBody:true};
 const [[body]]=entries,atom=a.atom.get(body);
 if(atom===undefined)return {missingAtom:true};
 const C=scope(after,q.owner,atom),B=scope(before,null,atom);
 if(!B||!C||B.fid===C.fid)return {missingEarlierBody:true};
 const [d,t]=q.D;
 const R=earlier(B,d,t),proof=[];
 let added=0,comparable=0;
 for(const f of C.faces){
  const S=f.surface;
  if(S.type!=='plane'||B.faces.some(g=>g.surface.type==='plane'&&samePlane(S.n,S.p,g.surface.n,g.surface.p)))continue;
  added++;
  const edges=allEdges(f), adj=[...new Set([...edges].flatMap(i=>C.shared.get(i)))].filter(o=>o!==f&&o.surface.type==='plane');
  const priorSupports=r=>r.F.every(g=>adj.some(h=>samePlane(g.surface.n,g.surface.p,h.surface.n,h.surface.p)));
  const tested=R.filter(priorSupports);
  if(!tested.length)continue;
  comparable++;
  const compare=(normal,at)=>samePlane(normal,at,S.n,S.p);
  const matches=tested.filter(r=>compare(r.normal,r.at));
  const controlDepth=tested.filter(r=>compare(r.normal,r.badDepth)).length;
  const controlAngle=tested.filter(r=>compare(r.badAngle,r.at)).length;
  const controlSign=tested.filter(r=>compare(r.normal,r.badSign)).length;
  const points=[...new Set([...edges].flatMap(i=>C.m.edges.get(i)?.v??[]))].map(i=>C.m.vertices.get(i)?.p).filter(Boolean);
  const rows=matches.map(r=>{
   const hits=r.rails.map(x=>points.map((v,i)=>[G.dist(v,x),i]).sort((a,b)=>a[0]-b[0])[0]??[null,-1]);
   const ok=points.length===4&&new Set(hits.map(x=>x[1])).size===4&&hits.every(v=>v[0]<=T);
   return {edge:r.id,polarity:r.polarity,turn:r.turn,residual:planeDistance(r.normal,r.at,S.p),
    normalResidual:G.norm(G.cross(r.normal,S.n)),beforeWalls:r.F.map(f=>f.id),
    trimCorners:points.length,fullTrim:ok,trimResidual:ok?Math.max(...hits.map(x=>x[0])):null};
  });
  proof.push({face:f.id,matches:rows,controlDepth,controlAngle,controlSign});
 }
 return {base:[j,null],before:[j,g.id],beforeOwner:B.fid,afterOwner:C.fid,baseFaces:C.faces.length,
         beforeFaces:B.faces.length,added,comparable,candidateEdges:R.length,proof};
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),file=createHash('sha256').update(b).digest('hex'),q=wanted.get(file);
 if(!q)continue;
 wanted.delete(file);
 const I=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz'))));
 const name=I.streams.find(s=>s.id===q.stream).name;
 const S=P.streams(b,codec),N=S[name.replace(/-ResolvedFeatures$/,'-Partition')]??S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
 if(!N)throw Error('no native stream');
 const sections=P.sections(N,0,codec).out,checks=[];
 for(const [j,s]of sections.entries()){
  if(s.kind!=='partition'||sections[j+1]?.kind!=='deltas')continue;
  const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
  if(parsed.error)continue;
  if(![...attribute(parsed.nodes).last.values()].includes(q.owner))continue;
  const tmp=[];
  const res=delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>{
   if(g.prev===0&&g.header[4]===0)tmp.push(compare(q,parsed,{...parsed,nodes:[...live.values()]},j,g));
  });
  if(!res.error&&!Object.keys(res.mismatch??{}).length)checks.push(...tmp);
 }
 out.push({file,stream:q.stream,code:q.code,owner:q.owner,type:q.typed,at:q.range,dimOffsets:q.where,
           d1Metres:q.D[0],d2Radians:q.D[1],checks});
}
if(wanted.size)throw Error('fixture missing');
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)),null,1));
