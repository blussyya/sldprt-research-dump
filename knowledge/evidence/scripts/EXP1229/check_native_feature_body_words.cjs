'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),seen=new Set(),rows=[],counts={};
const count=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const q of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 const h=q.file.slice(0,8);
 if(!W.has(h))W.set(h,new Map());
 const m=W.get(h);if(!m.has(q.stream))m.set(q.stream,[]);
 m.get(q.stream).push({file:h,stream:q.stream,code:q.code,at:q.at,feature:q.owner,kind:q.kind,atoms:q.bodyWords.slice(0,2),third:q.bodyWords[2],listWidths:q.lists.map(x=>x.length)});
}
function attributes(nodes,keys) {
 const N=new Map(nodes.map(n=>[n.index,n])),owners=new Map(),result=new Map();
 for(const a of nodes) {
  if(a.type!==81)continue;
  const o=N.get(a.values.owner),f=N.get(a.values.definition),s=N.get(f?.values.identifier)?.values.string;
  if(o?.type!==12||s!=='ATOM_ID_2001'&&s!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const w=a.values.fields.flatMap(x=>{const v=N.get(x);return v?.type===82?Array.from(v.values.values):[];});
  if(w.length!==1)continue;
  if(s==='LAST_BODY_MODIFYING_FEATURE_ID'){owners.set(o.index,w[0]);continue;}
  if(!keys.has(w[0]))continue;
  if(!result.has(w[0]))result.set(w[0],[]);
  result.get(w[0]).push([o.index,o.type,o.values.node_id??null,o.values.body_type??null]);
 }
 return new Map([...result.entries()].map(([k,v])=>[k,v.map(r=>[...r,owners.get(r[0])??null])]));
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex'), d=h.slice(0,8),Q=W.get(d);
 if(!Q||seen.has(d))continue;seen.add(d);
 const M=JSON.parse(zip.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw);
 for(const [i,R]of Q){
  const name=M.streams.find(q=>q.id===i).name.replace(/-ResolvedFeatures$/,'-Partition'),B=S[name]??(name.endsWith('Config-0-Partition')&&M.streams.filter(v=>v.type==='Config-N-ResolvedFeatures').length===1?S.Partition:null),
        want=new Set(R.flatMap(q=>q.atoms.flatMap(a=>[a-1,a,a+1]).concat(q.third))),states=[];
  if(B){
   const S0=P.sections(B,0).out;
   for(const [j,p]of S0.entries()){
    if(p.kind!=='partition')continue;
    const b=Buffer.from(p.body),o=XT.parse(b,true);if(o.error)continue;
    states.push([j,null,attributes(o.nodes,want)]);
    if(S0[j+1]?.kind!=='deltas')continue;
    const tmp=[];
    const q=delta(Buffer.from(S0[j+1].body),{bytes:b,parsed:o},XT,(g,V)=>tmp.push([j,g.id,attributes([...V.values()],want)]));
    if(!q.error&&!Object.keys(q.mismatch??{}).length)states.push(...tmp);
   }
  }
  for(const r of R){
   const A=states.map(([j,g,a])=>[j,g,...r.atoms.map(x=>a.get(x)??[]),a.get(r.third)??[]]).filter(q=>q[2].length||q[3].length||q[4].length);
   const existing=[2,3,4].map(i=>A.some(q=>q[i].length));
   const modifiers=[2,3,4].map(i=>A.some(q=>q[i].some(x=>x[4]===r.feature)));
   const earlier=[2,3,4].map(i=>A.some(q=>q[1]!==null&&q[i].length));
   const wrong=[-1,1].map(d=>states.some(q=>(q[2].get(r.atoms[0]+d)??[]).some(x=>x[4]===r.feature)));
   count('records');count('recordsWithPartition',+Boolean(states.length));
   count('thirdSameAsSecond',+(r.third===r.atoms[1]));
   count('firstAndSecondExist',+(existing[0]&&existing[1]));
   count('bothCurrentModifiers',+(modifiers[0]&&modifiers[1]));
   count('onlyFirstHasCurrentModifier',+(modifiers[0]&&!modifiers[1]));
   count('firstCurrentAndSecondAtDifferentHistory',+(modifiers[0]&&A.some(q=>q[1]!==null&&q[3].some(x=>x[4]!==null&&x[4]!==r.feature))));
   count('eligibleDistinctWordOwners',+(modifiers[0]&&r.atoms[0]!==r.atoms[1]&&existing[1]));
   count('firstModifierIndexNeighbors',wrong.filter(Boolean).length);
   count('firstPrimaryModifier',+A.some(q=>q[1]===null&&q[2].some(x=>x[4]===r.feature)));
   for(const i of [0,1,2]){count('withNative'+i,+existing[i]);count('modifier'+i,+modifiers[i]);count('earlier'+i,+earlier[i]);}
   rows.push({...r,nativeStates:states.length,existing,modifiers,wrong,matching:A});
  }

 }
}
if(seen.size!==W.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)}));
