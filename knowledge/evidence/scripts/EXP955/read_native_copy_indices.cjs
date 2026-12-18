'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),ass=require('node:assert/strict'),{createHash}=require('node:crypto');
const [root,maps,reader,report]=process.argv.slice(2).map(s=>p.resolve(s));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const rows=JSON.parse(fs.readFileSync(report)), wanted=new Map(),seen=new Set();
for(const q of rows){
 if(!wanted.has(q.file))wanted.set(q.file,[]);
 wanted.get(q.file).push(q);
}
function scan(obj,w,records,counts,stage){
 const I=new Map(obj.nodes.map(q=>[q.index,q]));
 for(const a of I.values()){
  if(a.type!==81)continue;
  const owner=I.get(a.values.owner),kind=I.get(I.get(a.values.definition)?.values.identifier)?.values.string;
  const v=a.values.fields.flatMap(i=>I.get(i)?.type===82?Array.from(I.get(i).values.values):[]);
  if(kind==='LAST_BODY_MODIFYING_FEATURE_ID'&&owner?.name==='BODY'&&v[0]===w.owner)counts.patternBodyStates.add(stage);
  if(kind!=='FACE_ID_2001'||owner?.type!==14||v[0]!==57||v[1]!==w.owner)continue;
  const k=v[7],ord=v[4];
  counts.copyStates.add(stage);
  counts.copyFaces.add(owner.index);
  if(!records.has(k))records.set(k,{sample:0,unique:new Set(),order:new Set(),ownerSeconds:new Set(),seedSeconds:new Set(),pairs:new Set(),nested:new Set(),hits:new Set()});
  const q=records.get(k);
  q.sample++;q.unique.add(owner.index+':'+ord+':'+v.slice(6,11).join(','));q.order.add(ord);
  q.ownerSeconds.add(v[2]);q.seedSeconds.add(v[8]);q.pairs.add(v.slice(4,6).join(","));q.nested.add(v.slice(6,12).join(","));q.hits.add([v[4],v[5],v[10],v[11]].join(","));
 }
}
for(const folder of ['original','new','online']){
 const dir=p.join(root,'test files '+folder);
 if(!fs.existsSync(dir))continue;
 for(const f of fs.readdirSync(dir,{recursive:true})){
  if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,f)),h=createHash('sha256').update(raw).digest('hex');
  if(!wanted.has(h)||seen.has(h))continue;seen.add(h);
  const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  const streams=P.streams(raw);
  for(const q of wanted.get(h)){
   const nm=m.streams[q.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
   const records=new Map(),counts={patternBodyStates:new Set(),copyStates:new Set(),copyFaces:new Set()};
   const fail=[];let stateCount=0;
   if(streams[nm]){
    const ss=P.sections(streams[nm],0).out;
    for(const [i,s] of ss.entries()){
     if(s.kind!=='partition')continue;
     const b=Buffer.from(s.body),base=XT.parse(b,true);
     if(base.error){fail.push('partition');continue;}
     scan(base,q,records,counts,i+':base');stateCount++;
     if(ss[i+1]?.kind!=='deltas')continue;
     const d=delta(Buffer.from(ss[i+1].body),{bytes:b,parsed:base},XT,(g,live)=>{
      scan({nodes:[...live.values()]},q,records,counts,i+':'+g.id);stateCount++;
     });
     if(d.error)fail.push('replay');
    }
   }
   q.native={states:stateCount,fail,counts:Object.fromEntries(Object.entries(counts).map(([k,v])=>[k,v.size])),
    bySeed:[...records].sort((a,b)=>a[0]-b[0]).map(([seed,v])=>[seed,v.sample,v.unique.size,[...v.order].sort((a,b)=>a-b),[...v.ownerSeconds].sort(),[...v.seedSeconds].sort(),[...v.pairs].sort(),[...v.nested].sort(),[...v.hits].sort()])};
  }
 }
}
ass.equal(seen.size,wanted.size);
console.log(JSON.stringify(rows,null,2));
