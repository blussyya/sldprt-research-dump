'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,proof]=process.argv.slice(2).map(v=>p.resolve(v));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync},W=new Map(),out=[],counts={},byTarget={};
for(const r of JSON.parse(fs.readFileSync(proof)).rows){
 const [h,i,c,a,slot,src,sk,target,kind,diff,config]=r;
 if(!W.has(h))W.set(h,new Map());
 const B=W.get(h);if(!B.has(i))B.set(i,[]);
 B.get(i).push({h,i,c,a,slot,src,sk,target,kind,diff,config});
}
function ownerIndex(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),R=new Map();
 for(const n of nodes){
  if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
  if(f?.type!==14||!w||w.length<4)continue;
  const id=f.values.node_id??f.index;
  if(!R.has(w[1]))R.set(w[1],new Set());
  R.get(w[1]).add(id);
 }
 return R;
}
function count(q,k,v=1){
 counts[k]=(counts[k]??0)+v;
 if(!byTarget[q.target])byTarget[q.target]={};
 const C=byTarget[q.target];
 C[k]=(C[k]??0)+v;
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(b).digest('hex'),Q=W.get(h.slice(0,8));
 if(!Q)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(b,codec);
 for(const [i,scopes]of Q){
  const name=M.streams[i].name;
  const raw=S[name.replace(/-ResolvedFeatures$/,'-Partition')]??S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const states=[];
  if(raw){
   const sections=P.sections(raw,0,codec).out;
   for(const [j,v]of sections.entries()){
    if(v.kind!=='partition')continue;
    const source=Buffer.from(v.body),parsed=XT.parse(source,true);
    if(parsed.error)continue;
    states.push([[j,null],ownerIndex(parsed.nodes)]);
    if(sections[j+1]?.kind!=='deltas')continue;
    const checked=[];
    const r=delta(Buffer.from(sections[j+1].body),{bytes:source,parsed},XT,(g,live)=>checked.push([[j,g.id],ownerIndex([...live.values()])]));
    if(!r.error&&!Object.keys(r.mismatch??{}).length)states.push(...checked);
   }
  }
  for(const q of scopes){
   count(q,'blocks');
   count(q,'configurationReadable',Number(states.length>0));
   const g=t=>states.filter(([,B])=>B.has(t)).map(([stage,B])=>[stage,B.get(t).size]);
   const owner=g(q.src),target=g(q.target),sketch=g(q.sk);
   const joint=states.filter(([,B])=>B.has(q.src)&&B.has(q.target)).map(([stage])=>stage);
   count(q,'stampedOwnerNative',Number(owner.length>0));
   count(q,'targetNative',Number(target.length>0));
   count(q,'targetPrimary',Number(target.some(x=>x[0][1]===null)));
   count(q,'enclosingSketchNative',Number(sketch.length>0));
   count(q,'ownerAndTargetInOneState',Number(joint.length>0));
   out.push([q.h,q.i,q.c,q.config,q.a,q.src,q.sk,q.target,states.length,owner,target,sketch,joint]);
  }
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify({counts,byTarget,rows:out.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[4]-b[4])},null,1));
