'use strict';

const {execFileSync}=require('node:child_process');
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,offsets,dimensions]=process.argv.slice(2).map(x=>p.resolve(x));
const scripts=p.resolve(__dirname,'..');
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),
      G=require(reader+'/src/geom/eval'),{build}=require(reader+'/src/brep/native');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},T=1e-9;
const key=(file,stream,id)=>file+':'+stream+':'+id;
const d=new Map(JSON.parse(fs.readFileSync(dimensions)).rows.map(r=>[key(r.file,r.stream,r.id),r.values[0][2]]));
const W=new Map(),out=[];
for(const r of JSON.parse(offsets.endsWith('.xz')?execFileSync('xz',['-dc',offsets]):fs.readFileSync(offsets))){
 if(r.unjoined.length||!r.pairs.length||r.pairs.some(q=>q.shape!=='PLANE'))continue;
 const groups=new Map();
 for(const q of r.pairs){
  const id=JSON.stringify(q.snapshot);
  if(!groups.has(id))groups.set(id,{stage:q.snapshot,shapes:[],scopes:new Map()});
  const R=groups.get(id);R.shapes.push(q);
  for(const x of q.closest)if(x.match)R.scopes.set(JSON.stringify(x.snapshot),x.snapshot);
 }
 const D=d.get(key(r.file,r.stream,r.feature));
 if(D===undefined)throw Error('missing archive D1');
 const selected=[...groups.values()].filter(q=>q.scopes.size===1).map(q=>[q.stage,[...q.scopes.values()][0],q.shapes]);
 if(!selected.length)continue;
 if(!W.has(r.file))W.set(r.file,[]);
 W.get(r.file).push({r,D,selected});
}
function attributes(parsed){
 const M=new Map(parsed.nodes.map(n=>[n.index,n])),attrs=new Map(),ids=new Map();
 for(const n of M.values()){
  if(n.type!==81)continue;
  const key=M.get(M.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['FACE_ID_2001','ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const owner=M.get(n.values.owner);
  if(!owner)continue;
  const v=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  if(!v.length)continue;
  if(key==='FACE_ID_2001'&&owner.type===14){
   const body=M.get(owner.values.shell||owner.values.front_shell)?.values.body;
   if(!body)continue;
   if(!ids.has(body))ids.set(body,[]);
   ids.get(body).push({id:owner.values.node_id,seed:v});
  }else if(owner.type===12&&v.length===1){
   if(!attrs.has(owner.index))attrs.set(owner.index,{});
   attrs.get(owner.index)[key]=v[0];
  }
 }
 return {attrs,ids};
}
function comparePlanes(a,b,bar=T){
 return Math.abs(G.dot(G.sub(a.p,b.p),a.n))<=bar&&G.norm(G.cross(a.n,b.n))<=1e-10;
}
function solve3(a,b,c){
 const D=G.dot(a.n,G.cross(b.n,c.n));
 if(Math.abs(D)<1e-10)return null;
 return G.mul(G.add(G.add(G.mul(G.cross(b.n,c.n),G.dot(a.n,a.p)),G.mul(G.cross(c.n,a.n),G.dot(b.n,b.p))),
                    G.mul(G.cross(a.n,b.n),G.dot(c.n,c.p))),1/D);
}
function verify(r,D,A,B,C){
 let after,before;
 try{after=build(A);before=build(B);}catch{return {buildError:true};}
 const AA=attributes(A),BB=attributes(B),out=[];
 for(const [body,bodyQ]of AA.attrs){
  if(bodyQ.LAST_BODY_MODIFYING_FEATURE_ID!==r.feature)continue;
  const beforeBody=[...BB.attrs].filter(([,x])=>x.ATOM_ID_2001===bodyQ.ATOM_ID_2001).map(x=>x[0]);
  const Q=after.faces.filter(f=>f.body===body),R=before.faces.filter(f=>beforeBody.includes(f.body));
  if(!Q.length||!R.length||Q.some(f=>f.surface.type!=='plane')||R.some(f=>f.surface.type!=='plane')){
   out.push({bodyAtom:bodyQ.ATOM_ID_2001,afterFaces:Q.length,beforeFaces:R.length,nonplanar:true});continue;
  }
  const afterNames=AA.ids.get(body)??[],beforeNames=beforeBody.flatMap(id=>BB.ids.get(id)??[]);
  const sourceFaces=new Map(R.map(f=>[f.id,f])),assigned=new Map(),scoped=new Map(C.map(q=>[q.face,q]));
  const shifted=new Map(),unmatched=[];let byName=0,fallback=0;
  for(const f of Q){
   if(scoped.has(f.id)){
    const q=scoped.get(f.id),source=q.closest.filter(x=>x.match&&sourceFaces.has(x.face));
    const K=source.map(x=>sourceFaces.get(x.face));
    const choices=K.map(s=>{const ds=s.sameSense?D:-D;return {p:G.sub(s.surface.p,G.mul(s.surface.n,ds)),n:s.surface.n};});
    if(!choices.length||choices.some(c=>!comparePlanes(c,f.surface))){
     unmatched.push(f.id);continue;
    }
    assigned.set(f.id,choices[0]);
    const S=K[0],ds=S.sameSense?D:-D;shifted.set(f.id,{p:G.sub(S.surface.p,G.mul(S.surface.n,ds+(ds>0?1e-6:-1e-6))),n:S.surface.n});
   }else{
    const raw=afterNames.filter(x=>x.id===f.id),keys=new Set(raw.map(x=>x.seed.slice(0,5).join(',')));
    const witnessed=beforeNames.filter(t=>keys.has(t.seed.slice(0,5).join(','))).map(x=>sourceFaces.get(x.id)).filter(Boolean);
    const possible=(witnessed.length?witnessed:R).filter(x=>comparePlanes(x.surface,f.surface));
    if(!possible.length){unmatched.push(f.id);continue;}
    if(witnessed.length)byName++;else fallback++;
    assigned.set(f.id,possible[0].surface);shifted.set(f.id,possible[0].surface);
   }
  }
  const incidents=new Map(),noEdge=new Set(),edgesUsed=new Set();
  for(const f of Q)for(const loop of f.loops)for(const use of loop.coedges){
   const edge=after.edges.get(use.edge);edgesUsed.add(use.edge);
   if(!edge?.v){noEdge.add(use.edge);continue;}
   for(const v of edge.v){
    if(!incidents.has(v))incidents.set(v,new Set());
    incidents.get(v).add(f.id);
   }
  }
  const results=[],predicted=new Map();
  for(const [id,F]of incidents){
   const sites=[...F].sort((a,b)=>a-b);
   if(sites.some(f=>!assigned.has(f)))continue;
   const options=[];
   for(let i=0;i<sites.length;i++)for(let j=i+1;j<sites.length;j++)for(let k=j+1;k<sites.length;k++){
    const q=[sites[i],sites[j],sites[k]],x=solve3(...q.map(f=>assigned.get(f)));
    if(x)options.push([q,x]);
   }
   if(!options.length)continue;
   const [q,X]=options[0],Y=after.vertices.get(id).p,control=solve3(...q.map(f=>shifted.get(f)));
   predicted.set(id,X);
   results.push({id,faces:q,checkedAlternatives:options.length,offsetFace:sites.some(f=>scoped.has(f)),
                 residual:G.dist(X,Y),float32:X.every((x,i)=>Object.is(Math.fround(x),Math.fround(Y[i]))),
                 numericF32:X.every((x,i)=>Math.fround(x)===Math.fround(Y[i])),
                 nearZeroF32:X.every((x,i)=>Object.is(Math.fround(x),Math.fround(Y[i]))||Math.abs(x)<1e-12&&Math.abs(Y[i])<1e-12),
                 agree:options.every(([,x])=>G.dist(X,x)<=T),control:control?G.dist(control,Y):null});
  }
  const finite={edges:edgesUsed.size,checkedStraight:0,maxSupportResidual:0,loops:0,closedLoops:0,holeFaces:0};
  for(const id of edgesUsed){
   const e=after.edges.get(id);
   if(e?.curve.type!=='line'||!e.v?.every(v=>predicted.has(v)))continue;
   finite.checkedStraight++;
   for(const v of e.v)finite.maxSupportResidual=Math.max(finite.maxSupportResidual,
     G.norm(G.cross(G.sub(predicted.get(v),e.curve.p),e.curve.d)));
  }
  for(const f of Q){
   finite.holeFaces+=f.loops.length>1;
   for(const l of f.loops){
    finite.loops++;
    const E=l.coedges.map(c=>{
     const e=after.edges.get(c.edge);
     if(!e?.v?.every(v=>predicted.has(v)))return null;
     return c.sense?e.v:[e.v[1],e.v[0]];
    });
    if(E.length&&E.every((e,j)=>e&&E[(j+1)%E.length]&&e[1]===E[(j+1)%E.length][0]))finite.closedLoops++;
   }
  }
  out.push({bodyAtom:bodyQ.ATOM_ID_2001,afterFaces:Q.length,beforeFaces:R.length,unmatched,noEdge:noEdge.size,
            vertices:incidents.size,sourcePlaneMatchesByName:byName,sourcePlaneMatchesByGeometry:fallback,
            changedPlaneMatches:scoped.size,finite,results});
 }
 return out;
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),key=createHash('sha256').update(raw).digest('hex');
 if(!W.has(key))continue;
 const queries=W.get(key);W.delete(key);
 const all=P.streams(raw,codec),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,key+'.json.gz'))));
 for(const {r,D,selected}of queries){
  const path=ix.streams.find(x=>x.id===r.stream).name.replace(/-ResolvedFeatures$/,'-Partition'),SS=P.sections(all[path],0,codec).out;
  const stagesNeeded=new Set(selected.flatMap(([a,b])=>[JSON.stringify(a),JSON.stringify(b)])),H=new Map();
  const append=(i,j,v)=>{const q=JSON.stringify([i,j]);if(stagesNeeded.has(q))H.set(q,v);};
  for(const [i,s]of SS.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   append(i,null,parsed);
   if(SS[i+1]?.kind==='deltas')delta(Buffer.from(SS[i+1].body),{bytes,parsed},XT,(g,live)=>{
    if(g.header[4]===0)append(i,g.id,{...parsed,nodes:[...live.values()]});
   });
  }
  for(const [past,before,C]of selected){
   const A=H.get(JSON.stringify(past)),B=H.get(JSON.stringify(before));
   if(!A||!B)throw Error('missing paired native stage');
   out.push({file:key,code:r.code,feature:r.feature,stream:r.stream,after:past,before,bodies:verify(r,D,A,B,C)});
  }
 }
}
if(W.size)throw Error('missing fixtures');
console.log(JSON.stringify(out,null,1));
