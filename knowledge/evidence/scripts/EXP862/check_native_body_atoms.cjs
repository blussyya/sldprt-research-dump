'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,index,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=JSON.parse(fs.readFileSync(index)),N=new Map();
for(const [h,c,i,g] of T.lists){
 if(!N.has(h))N.set(h,[]);
 N.get(h).push({c,i,g});
}
const result=[],fails=[],counts={};
const add=k=>counts[k]=(counts[k]??0)+1;
const ffi=(J,n)=>n.values.fields.flatMap(f=>J.get(f)?.type===82?Array.from(J.get(f).values.values):[]);
for(const dir of ['test files original','test files new','test files online']){
 if(!fs.existsSync(p.join(root,dir)))continue;
 for(const f of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(root,dir,f)),h=createHash('sha256').update(raw).digest('hex');
  const R=N.get(h);if(!R)continue;
  N.delete(h);
  add('foundParts');
  const stream=P.streams(raw),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const {c,i,g} of R){
   add('foundStreams');
   const name=ix.streams[i].name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!stream[name]){fails.push([h,c,i,'noNativePartition']);continue;}
   const by=new Map(),states=new Map();
   const wanted=new Set(g.flatMap(r=>r[3].map(o=>o[2])));
   function collect(parsed,id,to){
    const J=new Map(parsed.nodes.map(n=>[n.index,n])),own=new Map(),atoms=new Map();
    for(const n of parsed.nodes.filter(x=>x.type===81)){
     const s=J.get(J.get(n.values.definition)?.values?.identifier)?.values?.string;
     if(s!=='ATOM_ID_2001'&&s!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
     const n0=J.get(n.values.owner);
     if(n0?.type!==12)continue;
     const us=ffi(J,n);
     if(us.length===1)(s==='ATOM_ID_2001'?atoms:own).set(n0.index,us[0]);
    }
    const relevant=[...own].filter(([,k])=>wanted.has(k));
    const track={to,bodies:[...atoms].map(([b,v])=>[b,v,own.get(b)??null]),
                 edgeIds:new Set(parsed.nodes.filter(n=>n.type===16).map(n=>n.values.node_id))};
    states.set(id,track);
    for(const [bid,k] of relevant){
     if(!by.has(k))by.set(k,[]);
     by.get(k).push([id,bid,atoms.get(bid)??null,to]);
    }
   }
   const native=P.sections(stream[name],0).out;
   for(const [j,s] of native.entries()){
    if(s.kind!=='partition')continue;
    const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
    if(parsed.error){fails.push([h,c,i,'parse',j]);continue;}
    collect(parsed,'final:'+j,null);
    if(native[j+1]?.kind!=='deltas')continue;
    const d=delta(Buffer.from(native[j+1].body),{bytes,parsed},X,(q,live)=>{
     const now={...parsed,nodes:[...live.values()]};collect(now,q.id,q.to);
    });
    if(d.error||Object.keys(d.mismatch??{}).length)fails.push([h,c,i,'delta',j]);
   }
   const out=[];
   for(const [a,n,w,previous,group] of g){
    const feature=previous[0]?.[2]??null,A=[...new Set(group.map(x=>x[3]))];
    const exact=by.get(feature)?.filter(r=>A.length===1&&r[2]===A[0])??[];
    const other=by.get(feature)?.filter(r=>!A.includes(r[2]))??[];
    const prior=[];
    if(!previous.length)add('noFeature');
    else if(!exact.length)add('noOwnedState');
    else add('sameNativeOwner');
    if(w===n)add('countMatches');if(w===n&&exact.length)add('countPlusOwned');
    for(const [s0,b0,atom,d0] of exact){
     const d=states.get(d0);
     const matches=d?group.filter(row=>d.edgeIds.has(row[4])).length:null;
     const priorBody=d?.bodies.filter(r=>r[1]===atom)??[];
     prior.push([s0,atom,d0,matches,priorBody]);
    }
    out.push([a,n,w,feature,A,exact,other,prior]);
   }
   result.push([h,c,i,out]);
  }
 }
}
console.log(JSON.stringify({counts,fails,result,unseen:[...N.keys()]}));
