'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const wanted=new Map(),out=[];
const raw=JSON.parse(fs.readFileSync(report));
const T=1e-9,A=1e-10;
const bySource=process.argv.includes('--by-source-record');
for(const r of raw.rows){
 if(!wanted.has(r.file))wanted.set(r.file,[]);
 wanted.get(r.file).push({...r,states:0,nativeMatches:[],nonMatchingStates:0});
}
function distance(s,N,spec){
 const [p,id,type,at,a,b,C]=spec,U=G.unit(N);
 if(type==='line'&&s.name==='PLANE'){
  const {normal:n,pvec:P}=s.values,V=G.unit(n);
  if(Math.abs(G.dot(U,V))>A)return null;
  const predict=x=>Math.abs(G.dot(V,G.sub(x,P)));
  return [Math.max(predict(a),predict(b)),Math.max(predict(G.add(a,G.mul(V,1e-6))),predict(G.add(b,G.mul(V,1e-6))))];
 }
 if(type==='arc'&&C&&s.name==='CYLINDER'){
  const {axis:A0,pvec:P,radius:r}=s.values,V=G.unit(A0);
  if(G.norm(G.cross(U,V))>A)return null;
  const W=G.sub(C,P),center=G.norm(G.sub(W,G.mul(V,G.dot(W,V))));
  const distances=[a,b].map(x=>G.dist(x,C));
  return [Math.max(center,...distances.map(d=>Math.abs(d-r))),Math.max(center,...distances.map(d=>Math.abs(d+1e-6-r)))];
 }
 return null;
}
function trimDistance(L,F,G0,N){
 const {normal:n,origin:O}=N,U=G.unit(n);
 const project=p=>{const d=G.sub(p,O);return G.sub(d,G.mul(U,G.dot(d,U)));};
 return G0.map(e=>{
  if(e[2]!=='line')return null;
  const A=project(e[4]),B=project(e[5]),matches=[],tested=new Set();
  if(G.dist(A,B)<=T)return matches;
  for(let l=F.values.loop,c=0;l&&c++<4096;l=L.get(l)?.values.next){
   const lp=L.get(l),first=lp?.values.fin;
   if(!first)continue;
   let q=first;
   do{
    const fin=L.get(q),ed=L.get(fin?.values.edge),pos=L.get(ed?.values.fin);
    const other=L.get(pos?.values.other),f0=L.get(pos?.values.vertex),f1=L.get(other?.values.vertex);
    const a=L.get(f0?.values.point)?.values.pvec,b=L.get(f1?.values.point)?.values.pvec;
    const curve=L.get(ed?.values.curve);
    if(curve?.name==='LINE'&&a&&b&&Math.abs(G.dot(G.sub(a,b),U))<=T&&!tested.has(ed.index)){
     tested.add(ed.index);
     const X=project(a),Y=project(b);
     matches.push([ed.values.node_id??ed.index,Math.min(Math.max(G.dist(A,X),G.dist(B,Y)),
                                                     Math.max(G.dist(A,Y),G.dist(B,X)))]);
    }
    q=fin?.values.forward;
   }while(q&&q!==first&&c++<4096);
  }
  return matches.sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
 });
}
function verify(nodes,queries,stage){
 const L=new Map(nodes.map(n=>[n.index,n])),by=new Map(),last=new Map();
 for(const n of L.values()){
  if(n.type!==81)continue;
  const property=L.get(L.get(n.values.definition)?.values.identifier)?.values.string;
  const v=n.values.fields.flatMap(i=>L.get(i)?.type===82?Array.from(L.get(i).values.values):[]);
  if(property==='LAST_BODY_MODIFYING_FEATURE_ID'&&v.length===1){
   last.set(n.values.owner,v[0]);continue;
  }
  if(property!=='FACE_ID_2001'||v.length<7||v[0]!==83)continue;
  const face=L.get(n.values.owner),s=L.get(face?.values.surface);if(face?.type!==14||!s)continue;
  const key=[v[1],v[2]>>>0,...v.slice(4,7)].join(':');
  if(!by.has(key))by.set(key,[]);
  const body=L.get(face.values.shell||face.values.front_shell)?.values.body;
  by.get(key).push({face:face.values.node_id??face.index,s,body,native:face});
 }
 for(const q of queries){
  q.states++;
  const key=[q.owner,q.stamp,...q.keys].join(':');
  const names=by.get(key)??[];
  if(!names.length){q.nonMatchingStates++;continue;}
  for(const v of names){
   const compare=Q=>Q.map(x=>distance(v.s,q.normal,x));
   if(last.get(v.body)!==q.owner)continue;
   q.nativeMatches.push({stage,face:v.face,body:v.body,surface:v.s.name,
                         trimsP:trimDistance(L,v.native,q.primary,q),trimsS:trimDistance(L,v.native,q.secondary,q),
                         primary:compare(q.primary),secondary:compare(q.secondary)});
  }
 }
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),key=createHash('sha256').update(raw).digest('hex');
 if(!wanted.has(key))continue;
 const L=wanted.get(key);wanted.delete(key);
 const S=P.streams(raw,codec),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,key+'.json.gz'))));
 for(const stream of new Set(L.map(r=>r.stream))){
  const Q=L.filter(r=>r.stream===stream),name=ix.streams.find(s=>s.id===stream).name;
  const n=S[name.replace(/-ResolvedFeatures$/,'-Partition')];
  const tables=P.sections(n,0,codec).out;
  for(const [j,t]of tables.entries()){
   if(t.kind!=='partition')continue;
   const bytes=Buffer.from(t.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   verify(parsed.nodes,Q,[j,null]);
   if(tables[j+1]?.kind==='deltas')delta(Buffer.from(tables[j+1].body),{bytes,parsed},XT,(g,live)=>verify([...live.values()],Q,[j,g.id]));
  }
  for(const q of Q){
   const collect=(role,field,only=null)=>{
    const records=new Set(),best=[];
    for(const h of q.nativeMatches)for(const [i,r]of h[field].entries()){
     if(only!==null&&i!==only||!r||!h[role][i]||h[role][i][0]>T)continue;
     for(const [e,d]of r){
      if(d<=T)records.add([h.face,h.body,e].join(':'));
      best.push(d);
     }
    }
    return {faces:[...records].sort(),min:best.length?Math.min(...best):null};
   };
   out.push({file:q.file,stream:q.stream,at:q.at,owner:q.owner,child:q.child,poseAt:q.poseAt,
             nativeMatches:q.nativeMatches.length,primary:collect('primary','trimsP'),
             secondary:collect('secondary','trimsS'),
             ...(bySource?{primaryBySource:q.primary.map((r,i)=>({at:r[3],...collect('primary','trimsP',i)})),
                           secondaryBySource:q.secondary.map((r,i)=>({at:r[3],...collect('secondary','trimsS',i)}))}:{})});

  }
 }
}
if(wanted.size)throw Error('missing fixtures');
console.log(JSON.stringify(out,null,1));
