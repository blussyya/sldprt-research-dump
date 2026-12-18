'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const want=new Map(JSON.parse(fs.readFileSync(report)).map(r=>[r.file,r]));
const result=[];
function allAtoms(parsed,state,config){
 const hidden=new Set(parsed.hidden||[]);
 const N=new Map(parsed.nodes.map(x=>[x.index,x]));
 const owner=new Map();
 for(const n of parsed.nodes)if(n.type===81&&N.get(n.values.owner)?.type===12){
  const label=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','BODY_MATCH'].includes(label))continue;
  const a=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(!owner.has(n.values.owner))owner.set(n.values.owner,{});
  owner.get(n.values.owner)[label]=a;
 }
 return {state,config,atoms:[...owner].map(([ptr,a])=>[ptr,N.get(ptr).values.body_type,
  a.ATOM_ID_2001?.[0]??null,a.LAST_BODY_MODIFYING_FEATURE_ID?.[0]??null,hidden.has(ptr)])};
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),d=createHash('sha256').update(raw).digest('hex');
 if(!want.has(d))continue;
 const plan=want.get(d);want.delete(d);
 const streams=P.streams(raw,codec),source=Object.fromEntries(Object.entries(streams).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview)/i.test(k)));
 const prim=P.extractPrimary(raw,source,codec);
 const sources=[];
 for(const n of prim.candidates){
  const cfg=n.match(/Config-(\d+)/)?.[1]??null;
  const sections=P.sections(source[n],0,codec).out;
  const current=P.assemble(source,n,codec,{});
  if(!current.parsed.error)sources.push(allAtoms(current.parsed,n===prim.name?'selected':'unselected',cfg));
  for(const [j,s]of sections.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
   if(parsed.error)continue;
   const r=sections[j+1];
   if(r?.kind!=='deltas')continue;
   delta(Buffer.from(r.body),{bytes,parsed},X,(g,live)=>{
    sources.push(allAtoms({...parsed,nodes:[...live.values()]},[j,g.id],cfg));
   });
  }
 }
 const groups=plan.groups.map(g=>{
  const current=sources.filter(s=>typeof s.state==='string'&&Number(s.config)===g.config);
  if(current.length>1)throw Error('ambiguous fully parsed configuration');
  const head=current[0],other=sources.filter(s=>Array.isArray(s.state)&&Number(s.config)===g.config);
  const kind=plan.literalBodyClass==='moCompSurfaceBody_c'?3:1;
  const headAtoms=(head?.atoms??[]).filter(a=>a[1]===kind&&a[2]!==null);
  const expected=[...new Set(headAtoms.map(a=>a[2]))].sort((a,b)=>a-b);
  const byKey=new Map(headAtoms.map(a=>[a[2],a]));
  const range=g.entries.map(c=>{
   const a=byKey.get(c.firstAtom),b=byKey.get(c.secondAtom);
   const prior=other.flatMap(s=>s.atoms.filter(x=>x[1]===kind&&x[2]===c.secondAtom)
                              .map(x=>[s.state,x[0],x[3]]));
   return {at:c.componentAt,first:c.firstAtom,second:c.secondAtom,headFirst:a??null,headSecond:b??null,
           earlierSecondSamePointer:prior.filter(x=>a&&a[0]===x[1]),
           firstWordShiftMatches:c.neighborWords.map(v=>byKey.has(v[0])),
           secondWordShiftMatches:c.neighborWords.map(v=>byKey.has(v[1]))};
  });
  const keys=g.entries.map(c=>c.firstAtom).sort((a,b)=>a-b);
  return {config:g.config,count:g.count,read:g.entries.length,head:head?.state??null,
          nativeBodyAtoms:expected.length,hiddenBodies:headAtoms.filter(a=>a[4]).length,historyStates:other.length,
          exactFirstRoster:!!head&&keys.join(',')===expected.join(','),
          firstWordMatches:range.filter(r=>r.headFirst).length,secondWordMatches:range.filter(r=>r.headSecond).length,
          rows:range};
 });
 result.push({file:d,code:plan.code,stream:plan.stream,groups});
}
if(want.size)throw Error('missing source');
console.log(JSON.stringify(result.sort((a,b)=>a.file.localeCompare(b.file)),null,1));
