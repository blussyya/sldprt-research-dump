'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_sheet_body_lists.py'),root,maps]));
const out=[],seen=new Set();
for(const path of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(path))continue;
 const raw=fs.readFileSync(p.join(root,path)),hash=crypto.createHash('sha256').update(raw).digest('hex');
 if(seen.has(hash)||!A.lists.some(w=>w.file===hash))continue;
 seen.add(hash);
 const streams=P.streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
 for(const q of A.lists.filter(x=>x.file===hash)){
  const key=map.streams[q.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
  const states=[],blocks=P.sections(streams[key],0).out;
  function visit(j,id,from,parsed){
   assert(!parsed.error);
   const problems=topology(parsed).errors;
   assert(problems.every(x=>hash.startsWith('49282cec')&&
      ['NURBS 1823: control size','NURBS 1823: knot sizes'].includes(x)));
   const N=new Map(parsed.nodes.map(n=>[n.index,n])),attrs={};
   for(const n of parsed.nodes.filter(n=>n.type===81&&N.get(n.values.owner)?.type===12)){
    const name=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
    if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
    const values=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
    if(values.length===1)(attrs[n.values.owner]??={})[name]=values[0];
   }
   const bodies=Object.entries(attrs).map(([body,r])=>({body:Number(body),atom:r.ATOM_ID_2001??null,
     owner:r.LAST_BODY_MODIFYING_FEATURE_ID??null}));
   states.push({j,id,from,problems:problems.length,bodies});
  }
  for(const [j,s] of blocks.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
   visit(j,'final',null,parsed);
   if(blocks[j+1]?.kind!=='deltas')continue;
   const d=delta(Buffer.from(blocks[j+1].body),{bytes,parsed},X,(g,L)=>
      visit(j,g.id,g.to,{...parsed,nodes:[...L.values()]}));
   assert(!d.error&&!Object.keys(d.mismatch??{}).length);
   const final=states.find(x=>x.j===j&&x.id==='final');
   if(states.some(x=>x.j===j&&x.id===d.first))final.from=d.first;
  }
  const labels=q.rows.map(r=>{
    const tests=(atom,owner)=>states.flatMap(s=>s.bodies.filter(b=>b.atom===atom&&
      (owner===null||owner===b.owner)).map(b=>[s.j,s.id,b.body,b.owner,s.problems]));
    return {atom:r.atom,owner:r.owner,template:r.template,parents:r.parents,
      matches:tests(r.atom,r.owner),atomOnly:tests(r.atom,null),
      ownerNext:tests(r.atom,r.owner+1),atomNext:tests(r.atom+1,r.owner),roleSwapped:tests(r.owner,r.atom)};
  });
  const labelsByAtom=new Map(labels.map(x=>[x.atom,x]));
  const joins=labels.flatMap(x=>x.parents.map(i=>{
    const parent=labelsByAtom.get(i);
    const direct=x.matches.flatMap(([j,id,body])=>parent.matches
      .filter(([k,old,src])=>j===k&&states.some(s=>s.j===j&&s.id===id&&s.from===old))
      .map(([,old,src])=>[j,id,old,body,src]));
    return {child:x.atom,parent:i,direct};
  }));
  out.push({file:q.file,stream:q.stream,save:q.save,states:states.length,
    warningStates:states.filter(s=>s.problems).length,labels,joins});
 }
}
assert.equal(A.lists.length,out.length);
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream),null,2));
