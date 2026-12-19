'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,proof,positionReport]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const G=require(reader+'/src/geom/eval'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const W=new Map(),result=[],placements=new Map();
for(const a of JSON.parse(fs.readFileSync(positionReport)).rows){
 const k=[a.file,a.stream,a.nameAt].join(':');
 if(!placements.has(k))placements.set(k,[]);
 placements.get(k).push(a);
}
for(const r of JSON.parse(fs.readFileSync(proof)).rows){
 const [h,i,code,at,owner,[kind,position],n,faces,kinds,stamp]=r;
 if(!placements.has([h,i,at].join(':')))continue;
 if(!W.has(h))W.set(h,new Map());
 const S=W.get(h);
 if(!S.has(i))S.set(i,[]);
 S.get(i).push({h,i,code,at,owner,kind,position,n,faces,stamp,poses:placements.get([h,i,at].join(':'))});
}
const add=(obj,k,v=1)=>{obj[k]=(obj[k]??0)+v;};
function rows(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),out=[];
 for(const n of nodes){
  if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
  if(f?.type!==14||!w||w.length!==6||w[0]!==49)continue;
  const surf=N.get(f.values.surface),body=N.get(f.values.shell||f.values.front_shell)?.values.body;
  const axial=['CONE','CYLINDER'].includes(surf?.name)&&surf?.values.axis&&surf?.values.pvec;
  if(body==null||!surf)continue;
  out.push({f:f.values.node_id??f.index,owner:w[1],stamp:w[2]>>>0,kind:w[4],leaf:w[5],body,
    s:surf.name,sid:surf.index,axis:axial?G.unit(surf.values.axis):null,p:axial?surf.values.pvec:null});
 }
 return out;
}
function record(a,r,t){
 if(!a.axis)return;
 if(!t.pointComparisons.has(r.at))t.pointComparisons.set(r.at,{rows:new Map(),checked:0,control:0,alternate:new Map(),axesSeen:new Set()});
 const q=t.pointComparisons.get(r.at);
 for(const s of r.poses){
  if(G.norm(G.cross(a.axis,s.normal))>1e-10)continue;
  let drift=G.cross(s.normal,[1,0,0]);
  if(G.norm(drift)<.1)drift=G.cross(s.normal,[0,1,0]);
  drift=G.mul(G.unit(drift),1e-6);
  q.checked++;
  q.axesSeen.add([a.body,a.f].join(':'));
  for(const [slot,wordAt,word,v,variants]of s.samples){
   if(slot===r.position)for(const [i,w]of variants.entries()){
    const d=G.norm(G.cross(G.sub(w,a.p),a.axis));
    const key=[s.child,wordAt,i].join(':');
    const rec={mode:['flipU','flipV','halfTurn'][i],child:s.child,n:s.poseFlags,slot,residualMetres:d};
    if(d<=1e-9)q.alternate.set(key,rec);
   }
   const err=G.norm(G.cross(G.sub(v,a.p),a.axis));
   const other=G.norm(G.cross(G.sub(G.add(v,drift),a.p),a.axis));
   if(other<=1e-9)q.control++;
   if(err>1e-9)continue;
   const key=[s.child,wordAt].join(':');
   const match={child:s.child,poseAt:s.poseAt,offset:wordAt,slot,word,distMetres:err,poseMode:s.mode,
                eqSlot:slot===r.position,eqOneBased:slot+1===r.position,
                eqPointWord:word===r.position,eqPointWordPlusOne:word+1===r.position};
   const prev=q.rows.get(key);
   if(!prev||err<prev.distMetres)q.rows.set(key,match);
  }
 }
}
function test(nodes,t,stage){
 const all=rows(nodes);
 const groups=new Map();
 for(const a of all){
  if(!t.owners.has(a.owner))continue;
  const key=[a.body,a.owner,a.stamp].join(':');
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(a);
 }
 for(const group of groups.values()){
  const {body,owner,stamp}=group[0];
  for(const a of group){
   const scoped=t.reads.get([owner,a.kind,a.leaf].join(':'))??[];
   for(const x of scoped)
    if(x.stamp===stamp&&x.faces.some(([b,f])=>b===body&&f===a.f))record(a,x,t);
  }
 }

}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(raw).digest('hex'),Q=W.get(h.slice(0,8));
 if(!Q)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),Ss=P.streams(raw,codec);
 for(const [i,list]of Q){
  const stem=M.streams.find(s=>s.id===i).name;
  const b=Ss[stem.replace(/-ResolvedFeatures$/,'-Partition')]??Ss[stem.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  if(!b)throw Error('missing native stream');
  const sets=P.sections(b,0,codec).out;
  const reads=new Map();
  for(const a of list){
   const k=[a.owner,a.kind,a.position].join(':');
   if(!reads.has(k))reads.set(k,[]);
   reads.get(k).push(a);
  }
  const T={owners:new Set(list.map(a=>a.owner)),reads,pointComparisons:new Map()};
  for(const [j,v]of sets.entries()){
   if(v.kind!=='partition')continue;
   const B=Buffer.from(v.body),parsed=XT.parse(B,true);
   if(parsed.error)continue;
   test(parsed.nodes,T,[j,null]);
   if(sets[j+1]?.kind!=='deltas')continue;
   const trial={owners:T.owners,reads,pointComparisons:new Map()};
   const r=delta(Buffer.from(sets[j+1].body),{bytes:B,parsed},XT,(g,live)=>test([...live.values()],trial,[j,g.id]));
   if(r.error||Object.keys(r.mismatch??{}).length)continue;
   for(const [at,q]of trial.pointComparisons){
    if(!T.pointComparisons.has(at)){T.pointComparisons.set(at,q);continue;}
    const old=T.pointComparisons.get(at);
    old.checked+=q.checked;old.control+=q.control;
    for(const k of q.axesSeen)old.axesSeen.add(k);
    for(const [k,m]of q.alternate)old.alternate.set(k,m);
    for(const [k,u]of q.rows){
     const v=old.rows.get(k);
     if(!v||u.distMetres<v.distMetres)old.rows.set(k,u);
    }
   }
  }
  result.push({file:h.slice(0,8),i,code:list[0].code,rows:list.map(x=>{
                const t=T.pointComparisons.get(x.at);
                return [x.at,x.owner,x.kind,x.position,t?.checked??0,t?.control??0,
                        t?.axesSeen.size??0,[...(t?.rows.values()??[])],[...(t?.alternate.values()??[])]];
               })});
 }
}
if(W.size)throw Error('missing fixture');
const counts={},modes={},candidates=[];
for(const f of result)for(const [a,owner,kind,key,checks,drifts,faces,matched,alternate]of f.rows){
 add(counts,'withPose');
 if(checks)add(counts,'axesWithAlignedSketch');
 if(drifts)add(counts,'driftControlMatches');
 const correct=matched.some(w=>w.eqSlot);
 if(correct)add(counts,'anySlot');
 if(!correct&&alternate.length){
  add(counts,'newAlternateSlot');
  for(const mode of new Set(alternate.map(u=>u.mode)))add(counts,'new:'+mode);
 }
 if(!correct){
  candidates.push({file:f.file,code:f.code,stream:f.i,at:a,owner,kind,key,checks,faces,matched,alternate});
  if(!matched.length)continue;
 }
 if(!matched.length)continue;
 add(counts,'anyPosition');
 if(matched.length===1){
  add(counts,'onePosition');
  const w=matched[0];
  add(modes,w.poseMode);
  for(const k of ['eqSlot','eqOneBased','eqPointWord','eqPointWordPlusOne'])
   if(w[k])add(counts,k);
 }
 if(correct)candidates.push({file:f.file,code:f.code,stream:f.i,at:a,owner,kind,key,checks,faces,matched,alternate});
}
console.log(JSON.stringify({counts,modes,candidates},null,1));
