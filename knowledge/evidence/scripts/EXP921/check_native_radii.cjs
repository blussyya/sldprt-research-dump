'use strict';

// EXP-921. Compare stored legacy radii with new faces in the owning native body.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2,5).map(v=>p.resolve(v)),source=process.argv[5];
assert(['original','independent'].includes(source));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native'));
const {topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const C=['CYLINDER','SPHERE','TORUS'],T=1e-9;
const rows=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_radius_candidates.py'),root,maps,
  p.join(__dirname,'../EXP920/checked-'+source+'.json.xz'),source]));
const wanted=new Map();
for(const q of rows){
 const key=q.file+':'+q.stream;
 if(!wanted.has(key))wanted.set(key,[]);
 wanted.get(key).push(q);
}

function tags(N){
 const A=new Map(),M=new Map(),F=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','FACE_ID_2001'].includes(key))continue;
  const owner=n.values.owner,values=n.values.fields.flatMap(j=>{
   const v=N.get(j);return v?.type===82?Array.from(v.values.values):[];
  });
  if(key==='FACE_ID_2001'&&N.get(owner)?.type===14&&values.length>=5){
   if(!F.has(owner))F.set(owner,[]);
   F.get(owner).push(values);
  }
  if(values.length!==1||N.get(owner)?.name!=='BODY')continue;
  (key==='ATOM_ID_2001'?A:M).set(owner,values[0]);
 }
 return [A,M,F];
}

function inspect(pack,R){
 const owners=new Set(R.map(q=>q.owner)),states=new Map();
 function snapshot(X,id,to,segment){
  const N=new Map(X.nodes.map(q=>[q.index,q])),[A,M,F]=tags(N);
  const bodies=new Map(),ownedNew=new Map();
  for(const n of N.values()){
   if(n.type!==14)continue;
   const s=N.get(n.values.surface),shell=N.get(n.values.shell)??N.get(n.values.front_shell);
   if(!s||!shell||!A.has(shell.values.body))continue;
   const key=M.get(shell.values.body),claim=(F.get(n.index)??[]).filter(v=>v[0]===72&&v[1]===key);
   if(owners.has(key)&&claim.length){
    if(!ownedNew.has(key))ownedNew.set(key,[]);
    ownedNew.get(key).push({face:n.index,body:shell.values.body,name:s.name,values:s.values});
   }
   if(!C.includes(s?.name))continue;
   const body=shell.values.body;
   if(!bodies.has(body))bodies.set(body,[]);
   const v=s.values,r=s.name==='TORUS'?v.minor_radius:v.radius;
   const geom=JSON.stringify([s.name,r,v.major_radius,v.pvec??v.centre,v.axis]);
   const detail={face:n.index,node:n.values.node_id,surface:s.index,type:s.name,radius:r,geom,
                 claims:(F.get(n.index)??[]).map(q=>q.slice(0,5))};
   bodies.get(body).push(detail);
  }
  const matching=[...M].filter(([k,owner])=>owners.has(owner)&&A.has(k));
  const errors=matching.length?topology(X).errors.length:0;
  if(matching.some(([,v])=>[370,563,651].includes(v))){
   const Q=build(X),lookup=new Map();
   for(const f of Q.faces){
    const key=f.body+':'+f.displayId;
    if(lookup.has(key))throw Error('ambiguous native face');
    lookup.set(key,f);
   }
   for(const [owner,related] of ownedNew){
    if(![370,563,651].includes(owner))continue;
    for(const r of related){
     const v=N.get(r.face).values,k=v.section_node_id??v.node_id,f=lookup.get(r.body+':'+k);
     if(!f)throw Error('native face absent');
     r.trims=f.loops.flatMap(L=>L.coedges.map(c=>{
      const e=Q.edges.get(c.edge);let v=e.curve;
      while(v.type==='trimmed')v=v.basis;
      return {edge:e.id,type:v.type,radius:v.r};
     }));
    }
   }
  }
  states.set(segment+':'+id,{id,to,segment,A,M,bodies,matching,errors,ownedNew,allFaceIds:new Set([...N.values()].filter(x=>x.type===14).map(x=>x.index))});
 }
 const parts=P.sections(pack,0).out;
 for(const [i,q] of parts.entries()){
  if(q.kind!=='partition')continue;
  const b=Buffer.from(q.body),parsed=XT.parse(b,true);
  if(parsed.error)throw Error(parsed.error);
  const next=parts[i+1],id='final';
  snapshot(parsed,id,null,i);
  if(next?.kind!=='deltas')continue;
  const r=delta(Buffer.from(next.body),{bytes:b,parsed},XT,(g,live)=>{
   if(g.prev===0&&g.header[4]===0)states.get(i+':'+id).to=g.id;
   snapshot({...parsed,nodes:[...live.values()]},g.id,g.to,i);
  });
  if(r.error||Object.keys(r.mismatch??{}).length)throw Error(JSON.stringify(r.error??r.mismatch));
 }
 return R.map(q=>{
  const hits=[];
  for(const S of states.values())for(const [body,owner] of S.matching){
   if(owner!==q.owner)continue;
   const P=states.get(S.segment+':'+S.to),carriers=S.bodies.get(body)??[],olds=P?.bodies.get(body)??[];
   const oldGeom=new Set(olds.map(x=>x.geom)),oldFaceIds=new Set(olds.map(x=>x.face));
   const olderBody=!!P&&P.A.has(body),immediateNew=olderBody&&P.M.get(body)!==owner;
   const newCount=carriers.filter(x=>!oldGeom.has(x.geom)).length;
   const newCarriers=carriers.filter(x=>!oldGeom.has(x.geom)&&!oldFaceIds.has(x.face));
   const take=(a,r)=>a.filter(x=>Math.abs(x.radius-r)<=T);
   const positives=take(newCarriers,q.value);
   hits.push({
    state:S.id,prior:S.to,segment:S.segment,body,atom:S.A.get(body),olderAtom:P?.A.get(body)??null,
    olderOwner:P?.M.get(body)??null,immediateNew,olderBody,afterErrors:S.errors,
    newCount,otherOwned:(S.ownedNew.get(owner)??[]).filter(v=>!P?.allFaceIds.has(v.face)).map(v=>({face:v.face,type:v.name,blendType:v.values.blend_type,
      rangeBits:v.values.range?.map(x=>Object.is(Math.abs(x),q.value)),
      wrongRange:v.values.range?.map(x=>Math.abs(Math.abs(x)-q.value-1e-6)<=T),
      circularTrims:v.trims?.filter(e=>e.type==='circle').map(e=>[e.edge,Object.is(e.radius,q.value),
        Number.isFinite(e.radius)?Math.abs(e.radius-q.value):null]),noncircularTrims:v.trims?.filter(e=>e.type!=='circle').map(e=>e.type)})),newWithoutIds:newCarriers.length,oldAtRadius:take(olds,q.value).length,
    newAtWrongRadius:take(newCarriers,q.value+1e-6).length,
    matching:positives.map(v=>({face:v.face,type:v.type,surface:v.surface,exact:Object.is(v.radius,q.value),
                                residual:Math.abs(v.radius-q.value),ownerClaim:v.claims.some(v=>v[0]===72&&v[1]===owner)})),
   });
  }
  assert.equal(hits.length,1);
  const [hit]=hits;
  assert(hit.immediateNew&&hit.olderBody&&hit.atom===hit.olderAtom&&!hit.afterErrors&&!hit.newAtWrongRadius);
  assert(hit.matching.every(x=>x.ownerClaim&&x.exact));
  return {owner:q.owner,name:q.name,valueAt:q.valueAt,family:q.family,hits};
 });
}

const out=[];
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const v of fs.readdirSync(path,{recursive:true}).sort()){
  if(!v.toLowerCase().endsWith('.sldprt')||v.includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(path,v)),h=createHash('sha256').update(b).digest('hex');
  const needs=[...wanted.keys()].filter(k=>k.startsWith(h+':'));
  if(!needs.length)continue;
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),streams=P.streams(b);
  for(const k of needs){
   const R=wanted.get(k);wanted.delete(k);
   const stream=ix.streams[R[0].stream].name,pack=streams[stream.replace(/-ResolvedFeatures$/,'-Partition')];
   if(!pack)throw Error('missing native partition');
   const results=inspect(pack,R);
   out.push({file:h,stream:R[0].stream,results});
  }
 }
}
if(wanted.size)throw Error('missing checked fixtures');
const sorted=out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream);
const confirmed=sorted.flatMap(q=>q.results).filter(q=>q.family==='fillet');
const counts={faces:{},analytic:0,procedural:0,unproved:[],oldAtRadius:0};
for(const q of confirmed){
 const [h]=q.hits;
 const R=h.otherOwned.filter(x=>x.type==='BLENDED_EDGE');
 assert(R.every(x=>x.blendType==='R'&&x.rangeBits.length===2&&x.rangeBits.every(Boolean)&&!x.wrongRange.some(Boolean)));
 for(const x of h.otherOwned)counts.faces[x.type]=(counts.faces[x.type]??0)+1;
 counts.analytic+=h.matching.length;
 counts.procedural+=R.length;
 counts.oldAtRadius+=h.oldAtRadius>0;
 if(!R.length&&!h.matching.length)counts.unproved.push(q.owner);
}
assert.deepEqual([confirmed.length,counts.analytic,counts.procedural,counts.unproved],source==='original'?
 [19,67,14,[370]]:[149,138,1062,[]]);
console.log(JSON.stringify({counts,records:sorted},null,2));
