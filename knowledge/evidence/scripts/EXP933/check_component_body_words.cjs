'use strict';

// EXP-933. Verify both component words in counted edge and vertex lists against native body ownership.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,maps,reader,rows]=process.argv.slice(2).map(v=>p.resolve(v));
const all=JSON.parse(fs.readFileSync(rows));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {delta}=require('../EXP659/delta_with_forks.cjs');

function attributes(parsed){
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),bodies=new Map();
 for(const n of N.values()){
  if(n.type!==81||N.get(n.values.owner)?.name!=='BODY')continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  if(!bodies.has(n.values.owner))bodies.set(n.values.owner,{});
  bodies.get(n.values.owner)[key]=v[0];
 }
 return bodies;
}

const WID=c=>c<=10000?43:c===11000?67:c===12000?75:c<=16000?79:83;
const marker=Buffer.from('7dc39425ad49b2547dc39425ad49b2540000','hex');
const vertexLiteral=Buffer.concat([Buffer.from('ffff01000d00','hex'),Buffer.from('moVertexRef_c')]);

function bodies(R,b){
 const [edge,n]=R.edgeListWithCount,[vert,k]=R.vertexListWithCount,end=R.scope[1],a=edge+4+17;
 const prefix=b.subarray(a,a+19),starts=[];
 for(let x=b.indexOf(prefix,a);x>=0&&x<vert;x=b.indexOf(prefix,x+prefix.length))starts.push(x);
 assert.equal(starts.length,n);
 const aliases=new Set(starts.slice(1).map(x=>b.readUInt16LE(x-2)));
 assert(aliases.size<=1&&[...aliases].every(v=>v>=0x8000&&v<0xffff));
 const edgeBodies=starts.map(p=>{
  assert.equal(b.readUInt16LE(p+4),2);
  return {p,atom:b.readUInt32LE(p+11),companion:b.readUInt32LE(p+15),shifted:b.readUInt32LE(p+13)};
 });
 const v=[];
 for(let a=b.indexOf(marker,vert+17);a>=0&&a<end;a=b.indexOf(marker,a+marker.length)){
  const p=a-20;
  if(b.readUInt32LE(p)!==0xffffffff||b.readUInt32LE(p+4)!==0xffffffff||b.readUInt32LE(p+8)!==3)continue;
  const full=b.subarray(p-vertexLiteral.length,p).equals(vertexLiteral);
  const tag=p-(full?vertexLiteral.length:2),body=tag-1-WID(R.save);
  if(!full){const word=b.readUInt16LE(tag);assert(word>=0x8000&&word<0xffff);}
  assert.equal(b.readUInt16LE(body),2);
  assert.equal(b[tag-1],0);
  v.push({p,body,one:b.readUInt32LE(body+7),two:b.readUInt32LE(body+11)});
 }
 assert.equal(v.length,k);
 const ordered=v.every((q,i)=>R.sections[i].valueAt<q.p&&(i+1===k||q.p<R.sections[i+1].valueAt));
 assert(ordered);
 return {edgeBodies,vertexBodies:v};
}

function measure(raw,R,name){
 const pack=raw[name.replace(/-ResolvedFeatures$/,'-Partition')];
 if(!pack)return {withoutPartition:true,states:[]};
 const out=P.sections(pack,0).out,W=new Map(),targets=[];
 function visit(V,id,to,section){
  const a=attributes(V),own=[...a].filter(([,q])=>q.LAST_BODY_MODIFYING_FEATURE_ID===R.feature&&
    (R.firstLiteralAtom===null||q.ATOM_ID_2001===R.firstLiteralAtom));
  const x={id,to,section,a};
  W.set(section+':'+id,x);
  for(const [b,v]of own)targets.push({frame:x,body:b,atom:v.ATOM_ID_2001});
 }
 for(const [i,s]of out.entries()){
  if(s.kind!=='partition')continue;
  const b=Buffer.from(s.body),base=XT.parse(b,true);
  if(base.error)return {decodeError:true,states:[]};
  visit(base,'final',null,i);
  if(out[i+1]?.kind!=='deltas')continue;
  const d=delta(Buffer.from(out[i+1].body),{bytes:b,parsed:base},XT,(g,V)=>{
   if(g.prev===0&&g.header[4]===0)W.get(i+':final').to=g.id;
   visit({...base,nodes:[...V.values()]},g.id,g.to,i);
  });
  if(d.error||Object.keys(d.mismatch??{}).length)return {replayError:true,states:[]};
 }
 const states=[];
 for(const {frame:S,body,atom} of targets){
  let S0=S,path=[],seen=new Set();
  while(S0?.to){
   if(seen.has(S0.to))throw Error('state chain cycle');
   seen.add(S0.to);
   S0=W.get(S0.section+':'+S0.to);
   if(S0){
    const v=S0.a.get(body);
    path.push([S0.id,v?.ATOM_ID_2001??null,v?.LAST_BODY_MODIFYING_FEATURE_ID??null,
               [...S0.a.values()].filter(v=>v.ATOM_ID_2001===R.companion).length]);
   }
  }
  states.push({state:S.id,body,atom,ownMatches:R.atom===atom,companionMatches:R.companion===atom,
               onAncestors:path.filter(x=>x[1]===R.companion),onOtherBodies:path.filter(x=>x[3]>0&&x[1]!==R.companion),
               anywhere:[...W.values()].filter(x=>[...x.a.values()].some(v=>v.ATOM_ID_2001===R.companion)).length});
 }
 return {states};
}

const want=new Map();
for(const q of all.records){
 if(!want.has(q.file))want.set(q.file,[]);
 want.get(q.file).push(q);
}
const found=[];
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const rel of fs.readdirSync(path,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(path,rel)),h=createHash('sha256').update(bytes).digest('hex');
  const Q=want.get(h);
  if(!Q)continue;
  want.delete(h);
  const streams=P.streams(bytes),index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const R of Q){
   const sourceName=index.streams[R.stream].name,source=Buffer.from(streams[sourceName]);
   const {edgeBodies,vertexBodies}=bodies(R,source);
   const atoms=[...new Set(edgeBodies.map(q=>q.atom))],others=[...new Set(edgeBodies.map(q=>q.companion))];
   assert.equal(atoms.length,1);assert.equal(others.length,1);
   const [atom]=atoms,[companion]=others;
   Object.assign(R,{atom,companion});
   const native=measure(streams,R,sourceName);
   assert.equal(native.states.length,1);
   assert(native.states[0].ownMatches&&edgeBodies.every(q=>q.atom===atom&&q.shifted!==atom));
   found.push({file:h,save:R.save,stream:R.stream,feature:R.feature,atom,companion,edgeBodies,vertexBodies,...native});
  }
 }
}
assert.equal(want.size,0);
console.log(JSON.stringify(found.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.feature-b.feature),null,2));
