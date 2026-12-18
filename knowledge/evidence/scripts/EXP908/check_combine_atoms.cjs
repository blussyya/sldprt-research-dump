'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const configs=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_combine_atoms.py'),root,maps]));
const emitted=[];
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file))continue;
 const raw=fs.readFileSync(p.join(root,file)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(emitted.some(x=>x.file===sha))continue;
 const matches=configs.filter(x=>x.file===sha);
 if(!matches.length)continue;
 const streams=P.streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 for(const c of matches){
  const key=map.streams[c.stream].name,owner=c.owner;
  const group=c.sourceGroups.length===1?c.sourceGroups[0]:null;
  const rows=group?.sources??[];
  assert(new Set(rows.map(x=>x[1])).size===rows.length);
  const nkey=key.replace(/-ResolvedFeatures$/,'-Partition'),s=streams[nkey];
  const states=[],errors=[];
  function visit(part,id,to,j){
   if(part.error){errors.push('parse');return;}
   const N=new Map(part.nodes.map(n=>[n.index,n])),attrs={};
   const problems=topology(part).errors.length;
   for(const n of part.nodes.filter(x=>x.type===81&&N.get(x.values.owner)?.type===12)){
    const v=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
    if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(v))continue;
    const V=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
    if(V.length===1)(attrs[n.values.owner]??={})[v]=V[0];
   }
   const atoms=Object.entries(attrs).map(([n,v])=>({body:Number(n),atom:v.ATOM_ID_2001??null,owner:v.LAST_BODY_MODIFYING_FEATURE_ID??null}));
   states.push({id,to,j,problems,atoms});
  }
  const blocks=P.sections(s,0).out;
  for(const [j,t] of blocks.entries()){
   if(t.kind!=='partition')continue;
   const bytes=Buffer.from(t.body),parsed=X.parse(bytes,true);
   visit(parsed,'final',null,j);
   if(blocks[j+1]?.kind==='deltas'){
    const d=delta(Buffer.from(blocks[j+1].body),{bytes,parsed},X,(g,L)=>visit({...parsed,nodes:[...L.values()]},g.id,g.to,j));
    if(d.error||Object.keys(d.mismatch??{}).length)errors.push('delta');
    else if(states.some(o=>o.j===j&&o.id===d.first))states.find(o=>o.j===j&&o.id==='final').to=d.first;
   }
  }
  const requested=new Set(rows.map(x=>x[1]));
  const exact=states.filter(x=>x.atoms.some(b=>b.owner===owner)).map(x=>{
   const earlier=states.find(y=>y.j===x.j&&y.id===x.to);
   const payload=x.atoms.filter(b=>b.owner===owner);
   const shifted=c.shiftedResults.map(i=>payload.some(s=>s.atom===i));
   const remaining=earlier?.atoms.filter(b=>!requested.has(b.atom))??[];
   const samePairs=remaining.every(b=>x.atoms.some(v=>v.atom===b.atom&&v.owner===b.owner));
   const disappeared=[...requested].filter(i=>x.atoms.every(a=>a.atom!==i));
   return {after:x.id,before:x.to,outputs:payload,matchesStoredResult:payload.some(b=>b.atom===c.resultAtom),shifted,samePairs,
     disappearingSources:disappeared,beforeCount:earlier?.atoms.length??null,
     afterCount:x.atoms.length,matchedEarlier:earlier?.atoms.filter(a=>requested.has(a.atom))??[],
     absentEarlier:[...requested].filter(a=>!earlier?.atoms.some(s=>s.atom===a)),sourceCount:requested.size,
     warnings:[x.problems,earlier?.problems??null]};
  });
  assert(exact.some(x=>x.matchesStoredResult));
  assert(exact.every(x=>x.shifted.every(x=>!x)));
  const prior=states.filter(x=>requested.size&&[...requested].every(a=>x.atoms.some(b=>b.atom===a))).map(x=>[x.id,x.to,x.atoms.length]);
  emitted.push({file:sha,save:c.save,stream:c.stream,featureClass:c.classAt,owner,resultAtom:c.resultAtom,rows,exact,allSourcesCoexist:prior,states:states.length,errors});
 }
}
assert.equal(emitted.length,configs.length);
console.log(JSON.stringify(emitted.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream),null,2));
