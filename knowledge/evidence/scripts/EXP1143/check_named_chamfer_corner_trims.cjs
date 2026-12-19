'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report,earlierEdges,bevelComparison]=process.argv.slice(2,9).map(x=>p.resolve(x));
const privateFaces=process.argv.includes('--private-faces');
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},T=1e-9,A=1e-10;
const q0=JSON.parse(fs.readFileSync(report)).filter(q=>q.type==='Feature'&&q.dims.length===2&&q.dims[0][3]==='D1'&&q.dims[1][3]==='D2');
const wanted=new Map(),out=[];
const named=new Map(JSON.parse(fs.readFileSync(earlierEdges)).map(r=>[r.file,r]));
const planes=new Map(JSON.parse(fs.readFileSync(bevelComparison)).map(r=>[r.file,r]));
for(const q of q0){
 const shift=6000<=q.code&&q.code<=9000?4:0;
 const D=q.dims.map((n)=>n[4].find(j=>j[0]===shift)?.[1]??null);
 if(D.some(x=>x===null)||D[0]<=0||Math.abs(D[1]-Math.PI/4)>A)continue;
 if(named.has(q.file))wanted.set(q.file,{...q,D,where:q.dims.map(x=>x[2]+shift),nameCheck:named.get(q.file),supportCheck:planes.get(q.file)});
}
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
  predictions.push({id,F,turn,polarity,rails,normal:n(alpha),at:rails[0]});
 }
 return predictions;
}
function dedup(P){
 const d=P.filter((p,i)=>!i||G.dist(p,P[i-1])>1e-12);
 if(d.length>1&&G.dist(d[0],d.at(-1))<=1e-12)d.pop();
 return d;
}
function clip(P,H){
 if(!P.length)return P;
 const Q=[];
 const value=v=>G.dot(H.normal,G.sub(v,H.at));
 for(let i=0;i<P.length;i++){
  const a=P[i],b=P[(i+1)%P.length],u=value(a),v=value(b);
  const inside=u<=1e-12,next=v<=1e-12;
  if(inside)Q.push(a);
  if(inside!==next)Q.push(G.add(a,G.mul(G.sub(b,a),u/(u-v))));
 }
 return dedup(Q);
}
function span(F,M){
 if(F.loops.length!==1)return [];
 const Q=[];
 for(const c of F.loops[0].coedges){
  const e=M.edges.get(c.edge);
  if(curve(e?.curve)?.type!=='line'||e.v?.length!==2||!e.v.every(j=>M.vertices.has(j)))return [];
  const [u,v]=c.sense?e.v:[e.v[1],e.v[0]];
  Q.push([u,v]);
 }
 if(Q.some((a,i)=>a[1]!==Q[(i+1)%Q.length][0]))return [];
 return Q.map(a=>M.vertices.get(a[0]).p);
}
function metric(P,Q){
 if(!P.length||P.length!==Q.length)return {n:P.length,best:null};
 const D=[];
 for(let i=0;i<P.length;i++)for(const sign of [1,-1]){
  const order=Q.map((x,j)=>P[(i+sign*j+P.length)%P.length]);
  const err=Math.max(...order.map((x,j)=>G.dist(x,Q[j])));
  const bits=order.every((x,j)=>x.every((v,k)=>Object.is(Math.fround(v),Math.fround(Q[j][k]))));
  D.push({err,i,sign,bits});
 }
 D.sort((a,b)=>a.err-b.err||Number(b.bits)-Number(a.bits));
 return {n:P.length,best:D[0]};
}
function cornerCandidates(B,K,d){
 const at=new Map(),out=[];
 for(const r of K){
  if(r.polarity!==-1)continue;
  for(const v of B.m.edges.get(r.id).v){
   if(!at.has(v))at.set(v,[]);
   at.get(v).push(r);
  }
 }
 for(const [v,edges]of at){
  if(edges.length!==3)continue;
  const faces=[...new Map(edges.flatMap(r=>r.F).map(f=>[f.id,f])).values()].sort((a,b)=>a.id-b.id);
  if(faces.length!==3)continue;
  const N=faces.map(fNormal);
  if(Math.max(Math.abs(G.dot(N[0],N[1])),Math.abs(G.dot(N[0],N[2])),Math.abs(G.dot(N[1],N[2])))>A)continue;
  const src=B.m.vertices.get(v).p,normal=G.unit(G.add(N[0],G.add(N[1],N[2])));
  const V=[[0,1],[0,2],[1,2]].map(([i,j])=>G.add(src,G.mul(G.add(N[i],N[j]),-d)));
  out.push({v,edges:edges.map(e=>e.id),src,normal,at:V[0],V});
 }
 return out;
}
function compare(q,after,before,j,g){
 const a=attribute(after.nodes),entries=[...a.last].filter(([,j])=>j===q.owner);
 if(entries.length!==1)return {missingBody:true};
 const [[body]]=entries,atom=a.atom.get(body);
 const C=privateFaces?{fid:q.owner}:scope(after,q.owner,atom),B=scope(before,null,atom);
 if(!B||!C||B.fid===C.fid)return {missingEarlierBody:true};
 const [d,t]=q.D,E=earlier(B,d,t),named=q.nameCheck.checks.map(r=>r.complete[0].edge);
 const keepSet=new Set(named),K=E.filter(e=>keepSet.has(e.id));
 const touches=(A,B)=>A.some(x=>B.includes(x));
 const earlierCandidates=new Map(),corners=cornerCandidates(B,K,d),pureBevels=[];
 for(const r of K){
  const v=B.m.edges.get(r.id).v;
  const initial=[r.rails[0],r.rails[2],r.rails[3],r.rails[1]];
  const local=K.filter(q=>q.id!==r.id&&q.polarity===-1&&touches(v,B.m.edges.get(q.id).v));
  const by=(planes)=>planes.reduce(clip,initial);
  const corner= corners.filter(q=>v.includes(q.v));
  const anchors=[...initial,...corner.flatMap(q=>q.V)];
  const snap=P=>dedup(P.map(v=>{
   const W=anchors.map(x=>[G.dist(x,v),x]).sort((a,b)=>a[0]-b[0]);
   return W[0][0]<=1e-12?W[0][1]:v;
  }));
  if(privateFaces)
   pureBevels.push({key:r.id,kind:'bevel',positions:by([...corner,...local]),
                    axis:G.unit(G.sub(initial[1],initial[0])),normal:r.normal,raw:initial});
  earlierCandidates.set(r.id,{initial,edgeOnly:by(local),cornerOnly:by(corner),
   cornerThenEdge:by([...corner,...local]),edgeThenCorner:by([...local,...corner]),
   anchored: snap(by([...corner,...local])),
   localNeighbours:local.length,polarity:r.polarity});
 }
 if(privateFaces){
  const pureCorners=corners.map(x=>({key:x.v,kind:'corner',positions:x.V,normal:x.normal}));
  return {before:[j,g.id],beforeOwner:B.fid,faces:[...pureBevels,...pureCorners]};
 }
 const newPlanes=new Map(q.supportCheck.checks[0].proof.flatMap(r=>r.matches.map(m=>[m.edge,r.face])));
 const proof=[];
 for(const [edge,v]of earlierCandidates){
  if(!newPlanes.has(edge))continue;
  const face=newPlanes.get(edge),f=C.faces.find(x=>x.id===face),exact=f?span(f,C.m):[];
  const stats=Object.fromEntries(Object.entries(v).filter(([k,V])=>Array.isArray(V)).map(([k,V])=>[k,metric(V,exact)]));
  proof.push({edge,face,witnessSize:exact.length,localNeighbours:v.localNeighbours,
              polarity:v.polarity,stats});
 }
 const cornerChecks=corners.map(r=>{
  const matches=C.faces.filter(f=>f.surface.type==='plane'&&samePlane(r.normal,r.at,f.surface.n,f.surface.p));
  const one=matches.map(f=>({face:f.id,vertices:metric(r.V,span(f,C.m))}));
  const control=G.add(r.src,G.mul(G.sub(r.at,r.src),.5));
  const shifted=C.faces.filter(f=>f.surface.type==='plane'&&samePlane(r.normal,control,f.surface.n,f.surface.p));
  return {vertex:r.v,edges:r.edges,matches:one,control:shifted.length};
 });
 return {before:[j,g.id],beforeOwner:B.fid,earlierNamed:named.length,cornerChecks,
         predictors:K.length,proof};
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
