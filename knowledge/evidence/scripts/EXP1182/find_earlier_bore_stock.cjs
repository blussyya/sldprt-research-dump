'use strict';

// Follow only the verified main path from the saved body toward older states.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,clipProof,stamped]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition'));
const XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),terms=new Map(),counts={},report=[];
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}
const key=(h,i,a)=>[h,i,a].join(':');
for(const x of JSON.parse(fs.readFileSync(stamped)).rows){
 const [h,i,c,a,owner,role,n,faces,tag,stamp]=x;
 terms.set(key(h,i,a),[owner,stamp,role]);
}
for(const r of JSON.parse(fs.readFileSync(clipProof)).rows){
 const [h,i,c,o,at,face,role,nominal,err,variants,st]=r;
 if(!W.has(h))W.set(h,new Map());
 const f=W.get(h);
 if(!f.has(i))f.set(i,[]);
 const v=terms.get(key(h,i,at));if(!v)continue;
 f.get(i).push({h,i,c,o,at,face,role,nominal,st,stamp:v[1],slot:v[2][1]});
}

function ids(model, owners){
 const N=new Map(model.nodes.map(a=>[a.index,a]));
 const match=new Map(),faceBody=new Map(),bodyGuid=new Map();
 for(const x of model.nodes){
  if(x.type===14){
   const shell=N.get(x.values.shell||x.values.front_shell);
   faceBody.set(x.values.node_id??x.index,shell?.values?.body);
  }
  if(x.type!==81)continue;
  const owner=N.get(x.values.owner),def=N.get(x.values.definition);
  const name=N.get(def?.values.identifier)?.values.string;
  if(name==='SW_INTERNAL_BODY_NAME'&&owner?.type===12){
   const all=x.values.fields.flatMap(j=>{const v=N.get(j)?.values?.values;return typeof v==='string'?[v]:Array.from(v??[]);});
   for(const v of all)if(typeof v==='string'&&/^[a-fA-F0-9-]{36}$/.test(v))bodyGuid.set(owner.index,v);
  }
  if(name!=='FACE_ID_2001'||owner?.type!==14)continue;
  const v=N.get(x.values.fields[2])?.values?.values;
  if(v?.length!==6||v[0]!==49)continue;
  const k=[v[1],v[2]>>>0].join(':');
  if(!owners.has(k))continue;
  if(!match.has(k))match.set(k,new Set());
  match.get(k).add(owner.values.node_id??owner.index);
 }
 return {N,match,faceBody,bodyGuid};
}

for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!file.toLowerCase().endsWith('.sldprt'))continue;
 const raw=fs.readFileSync(p.join(root,file)),digest=createHash('sha256').update(raw).digest('hex'),h=digest.slice(0,8),scopes=W.get(h);
 if(!scopes)continue;
 W.delete(h);
 const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,digest+'.json.gz'))));
 const S=P.streams(raw);
 for(const [i,Q]of scopes){
  if(!Q.length)continue;
  const f=m.streams.find(s=>s.id===i);
  const n=f.name.replace(/-ResolvedFeatures$/, '-Partition');
  const b=S[n]??S[n.split('/').at(-1)]??(f.name.endsWith('Config-0-ResolvedFeatures')?(S.Partition??S['Contents/Partition']):null);
  if(!b)continue;
  const Y=new Set(Q.map(q=>[q.o,q.stamp].join(':')));
  const parts=P.sections(b,0).out;
  for(const [j,v]of parts.entries()){
   if(v.kind!=='partition'||parts[j+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(v.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   let later=ids(parsed,Y),laterStage=null;
   const hits=[];
   const u=delta(Buffer.from(parts[j+1].body),{bytes,parsed},XT,(s,nodes)=>{
    if(s.header[4]!==0)return;
    const model={...parsed,nodes:[...nodes.values()]};
    const early=ids(model,Y);
    const jobs=Q.filter(q=>{
     const k=[q.o,q.stamp].join(':');
     return later.match.get(k)?.has(q.face)&&!early.match.has(k)&&
       q.st.some(e=>e[2].some(k=>k[0]===j&&k[1]===laterStage));
    });
    if(jobs.length){
     let M;
     try{M=build(model);}catch{M=null;}
     for(const q of jobs){
      const body=later.faceBody.get(q.face);
      if(early.N.get(body)?.type!==12)continue;
      const sameGuid=!!later.bodyGuid.get(body)&&later.bodyGuid.get(body)===early.bodyGuid.get(body);
      const priorFaces=M?.faces.filter(f=>early.faceBody.get(f.id)===body)??[];
      const shared=priorFaces.filter(f=>later.faceBody.get(f.id)===body).map(f=>f.id);
      hits.push({h,i,c:q.c,owner:q.o,at:q.at,face:q.face,role:q.role,body,partition:j,later:laterStage,earlier:s.id,
                 sameGuid,previousFaces:priorFaces.length,sharedFaces:shared.length,
                 previousAllPlanar:priorFaces.length>0&&priorFaces.every(f=>f.surface?.type==='plane')});
     }
    }
    later=early;laterStage=s.id;
   });
   if(u.error||Object.keys(u.mismatch??{}).length)continue;
   report.push(...hits);
  }
 }
}
if(W.size)throw Error('missing scoped parts');
for(const q of report){
 bump('disappearingOwnerRows');
 bump('persistentGuidRows',+q.sameGuid);
 bump('sharedFacesRows',+(q.sharedFaces>0));
 bump('earlierPlanarStockRows',+q.previousAllPlanar);
}
console.log(JSON.stringify({counts,report},null,1));
