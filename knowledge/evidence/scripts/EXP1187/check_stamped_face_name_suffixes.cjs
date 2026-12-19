'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const target=new Set([44,46,78,100]),widths=new Map([[44,2],[46,2],[78,1],[100,2]]);
const W=new Map(),U=[],stats={rows:0,hasPartition:0,hasOwner:0,targetExact:0,shiftAlt:0,typeAlt:0,accepted:0};
for(const q of JSON.parse(fs.readFileSync(report)).rows){
 if(!W.has(q.file))W.set(q.file,new Map());
 const config=W.get(q.file);
 if(!config.has(q.stream))config.set(q.stream,[]);
 config.get(q.stream).push(q);
 stats.rows++;
}

function compare(nodes,byOwner,out,stage,sectionKind){
 const N=new Map(nodes.map(n=>[n.index,n])),classKeys=new Set();
 for(const n of nodes){
  if(n.values.string==='FACE_ID_2001')classKeys.add(n.index);
 }
 const defs=new Set(nodes.filter(n=>classKeys.has(n.values.identifier)).map(n=>n.index));
 for(const n of nodes){
  if(n.type!==81||!defs.has(n.values.definition))continue;
  const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
  if(f?.type!==14||!w||w.length<5)continue;
  const Q=byOwner.get(w[1]+':'+(w[2]>>>0));
  if(!Q)continue;
  const words=Array.from(w).slice(4),id=f.values.node_id??f.index,
        body=N.get(f.values.shell||f.values.front_shell)?.values.body;
  if(body==null)continue;
  const surface=N.get(f.values.surface)?.name??'unknown',typ=w[0],k=[typ,body,id,surface].join(':');
  for(const r of Q){
   if(!out.has(r.at))out.set(r.at,{full:Array.from({length:5},()=>new Map()),first:new Map()});
   const C=out.get(r.at);
   if(target.has(typ)&&words.length===widths.get(typ)&&words[0]===r.words[2][0])C.first.set(k,[typ,body,id,surface]);
   if(4*words.length>r.outsideEnds-r.keyAt)continue;
   for(const [j,c]of r.words.entries()){
    if(c.length<words.length||!words.every((v,i)=>v===c[i]))continue;
    if(!C.full[j].has(k))C.full[j].set(k,[typ,body,id,surface,words,stage,sectionKind]);
   }
  }
 }
}

function merge(out,T){
 for(const [at,C]of T){
  if(!out.has(at)){out.set(at,C);continue;}
  const B=out.get(at);
  for(const [k,v]of C.first)if(!B.first.has(k))B.first.set(k,v);
  for(const [j,S]of C.full.entries())for(const [k,v]of S)if(!B.full[j].has(k))B.full[j].set(k,v);
 }
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(b).digest('hex'),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),Ss=P.streams(b,codec);
 for(const [i,r]of Q){
  const stem=M.streams.find(s=>s.id===i).name;
  const raw=Ss[stem.replace(/-ResolvedFeatures$/,'-Partition')]??Ss[stem.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  if(!raw)continue;
  stats.hasPartition+=r.length;
  const sections=P.sections(raw,0,codec).out,byOwner=new Map(),out=new Map();
  for(const q of r){
   const k=q.owner+':'+q.stamp;
   if(!byOwner.has(k))byOwner.set(k,[]);
   byOwner.get(k).push(q);
  }
  for(const [j,v]of sections.entries()){
   if(v.kind!=='partition')continue;
   const B=Buffer.from(v.body),parsed=XT.parse(B,true);
   if(parsed.error)continue;
   compare(parsed.nodes,byOwner,out,[j,null],'base');
   if(sections[j+1]?.kind!=='deltas')continue;
   const trial=new Map();
   const replay=delta(Buffer.from(sections[j+1].body),{bytes:B,parsed},XT,
       (g,live)=>compare([...live.values()],byOwner,trial,[j,g.id],'delta'));
   if(!replay.error&&!Object.keys(replay.mismatch??{}).length)merge(out,trial);
  }
  stats.hasOwner+=out.size;
  for(const x of r){
   const v=out.get(x.at);
   if(!v)continue;
   const center=[...v.full[2].values()],hit=center.filter(([t,b,f,s,w])=>target.has(t)&&w.length===widths.get(t));
   if(!hit.length)continue;
   const typeAlt=new Set(center.map(x=>x[0])).size>1,shiftAlt=v.full.some((q,j)=>j!==2&&q.size);
   stats.targetExact++;
   stats.typeAlt+=typeAlt;
   stats.shiftAlt+=shiftAlt;
   stats.accepted+=!typeAlt&&!shiftAlt;
   const types=new Set(hit.map(x=>x[0]));
   U.push({file:h.slice(0,8),stream:i,saveCode:x.code,keyAt:x.keyAt,owner:x.owner,
      context:x.context,declaration:x.declaration??null,verb:x.afterLabel??null,room:x.outsideEnds-x.keyAt,headerTags:[x.shortClass,x.fr,x.doc],
      center,first:[...v.first.values()].filter(q=>types.has(q[0])),typeAlt,shiftAlt});
  }
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify({stats,rows:U.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.keyAt-b.keyAt)},null,1));
