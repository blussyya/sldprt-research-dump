'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),z=require('node:zlib'),assert=require('node:assert/strict');
const [R,E,D,S,V]=process.argv.slice(2).map(q=>path.resolve(q));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),L=require(E+'/EXP1284/native_selection.cjs').library(R,E);
const ledger=new Map(JSON.parse(fs.readFileSync(V)).frames.map(r=>[[r.h,r.stream,r.frame].join(':'),r]));
const {delta}=require(E+'/EXP659/delta_with_forks.cjs');
const proof=JSON.parse(fs.readFileSync(S)),picks=proof.rows.filter(r=>r[8]==='localOnlyBaseline'&&r[5]===r[6]&&r.at(-1)==='member1');
assert(picks.length===183);
const wanted=new Map();
for(const r of picks){const a=wanted.get(r[0])??[];a.push(r);wanted.set(r[0],a);}
const G=Buffer.from(P.GUID),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync}, out=[];
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
function local(data){
  const out=[];
  for(let p=data.indexOf(G);p>=4;p=data.indexOf(G,p+1)){
    const end=p+data.readUInt32LE(p-4);
    if(end>data.length)continue;
    const s=P.sections(data.subarray(0,end),p-4,codec);
    if(!s.error&&s.out.length===1&&['plain','partition'].includes(s.out[0].kind))out.push(s.out[0]);
  }
  return out;
}
function frame(s,index,source){
  const bytes=Buffer.from(s.body), digest=sha(bytes),g=X.parse(bytes,true);
  if(g.error||!g.terminated||g.total!==g.consumed)return {index,source,digest,refusal:true,at:s.start};
  return {index,source,digest,at:s.start,g,bodies:L.bodies(g)};
}
for(const f of fs.readdirSync(D,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(D,f)),h=sha(raw),cases=wanted.get(h);
 if(!cases)continue;wanted.delete(h);
 const A=L.archive(raw),cfg=cases[0][5];
 assert(cases.every(r=>r[5]===cfg&&r[4]===A.code));
 const locals=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n));
 const ordinary=A.names.filter(n=>new RegExp('^(?:Contents/)?(?:Config-'+cfg+'-)?Partition$','i').test(n)&&(!/\/Partition$/i.test(n)||cfg===0||n.includes('Config-'+cfg+'-')));
 assert.equal(locals.length,1);assert(ordinary.length<=1);
 const lb=A.read(locals[0]),parts=ordinary.length?P.sections(A.read(ordinary[0]),0,codec):{out:[],error:null};
 const frames=[...local(lb).map((s,j)=>frame(s,j,'local')),...parts.out.flatMap((s,j)=>s.kind==='partition'?[frame(s,j,'primary')]:[])];
 const physical=new Map();
 for(const r of cases){const k=r[3]+':'+r[13];const a=physical.get(k)??[];a.push(r);physical.set(k,a);}
 const groups=[];
 for(const ls of physical.values()){
   const [r]=ls;
   const previous=ledger.get([h,r[1],r[2]].join(':'));
   assert(previous?.expandedDigest===r[3]&&previous.streamDigest===sha(lb));
   const exact=frames.filter(q=>q.digest===r[3]&&q.source==='local'&&q.at===previous.offsets[0]);
   assert.equal(exact.length,1);const [f]=exact;
   assert(!f.refusal);
   const b=f.bodies.find(b=>b.ptr===r[13]);
   assert(b?.member===1);
   const N=new Map(f.g.nodes.map(n=>[n.index,n]));
   function root(face){
     const ids=new Set();
     for(const k of ['shell','front_shell']){
       const sh=N.get(face.values[k]);
       if(sh?.type!==13)return null;
       if(sh.values.body)ids.add(sh.values.body);
       if(sh.values.region){const q=N.get(sh.values.region);if(q?.type!==19||!q.values.body)return null;ids.add(q.values.body);}
     }
     return ids.size===1?[...ids][0]:null;
   }
   const ownedFaces=f.g.nodes.filter(q=>q.type===14&&root(q)===b.ptr), faceSet=new Set(ownedFaces.map(x=>x.index));
   const loops=f.g.nodes.filter(q=>q.type===15&&faceSet.has(q.values.face)),loopSet=new Set(loops.map(q=>q.index));
   const fins=f.g.nodes.filter(q=>q.type===17&&loopSet.has(q.values.loop)),finSet=new Set(fins.map(q=>q.index));
   const edges=f.g.nodes.filter(q=>q.type===16&&q.values.owner===b.ptr),edgeSet=new Set(edges.map(q=>q.index));
   const trims=f.g.nodes.filter(q=>q.type===133&&(finSet.has(q.values.owner)||edgeSet.has(q.values.owner)));
   const directTrims=trims.filter(q=>N.get(q.values.owner)?.values.curve===q.index);
   const matches=b.atom===null?[]:frames.flatMap(q=>(q.bodies??[]).filter(n=>n.atom===b.atom).map(n=>[q.source,q.index,q.digest,n.ptr,n.member,n.modifier,n.faces]));
   const faceIds=ownedFaces.map(q=>q.values.node_id);
   assert(ls.every(x=>faceSet.has(x[12])));
   groups.push({stream:r[1],frame:r[2],digest:r[3],body:b.ptr,atom:b.atom,modifier:b.modifier,gridCount:ls.length,
      faces:ownedFaces.length,loops:loops.length,fins:fins.length,trims:trims.length,directTrims:directTrims.length,
      uniqueFaceIds:new Set(faceIds).size,matches});
 }
 const atoms=new Set(groups.map(x=>x.atom)), history=[];
 for(let j=0;j<parts.out.length-1;j++){
   if(parts.out[j].kind!=='partition'||parts.out[j+1].kind!=='deltas')continue;
   const bytes=Buffer.from(parts.out[j].body),parsed=X.parse(bytes,true),hits=[];
   assert(parsed.terminated&&!parsed.error&&parsed.total===parsed.consumed);
   let n=0,forked=0;
   const r=delta(Buffer.from(parts.out[j+1].body),{bytes,parsed},X,(g,live)=>{
     n++;if(g.header[4]!==0)forked++;
     const matches=L.bodies({nodes:[...live.values()]}).filter(b=>atoms.has(b.atom));
     if(matches.length)hits.push([g.id,g.header[4]!==0,matches.map(b=>[b.ptr,b.atom,b.member,b.modifier,b.faces])]);
   });
   const guarded=!r.error&&!Object.keys(r.mismatch??{}).length;
   history.push([j,guarded,n,forked,guarded?hits:[]]);
 }
 out.push({h,cfg,history,save:A.code,localStreamDigest:sha(lb),ordinaryKinds:parts.out.map(q=>q.kind),ordinaryError:!!parts.error,
  frames:frames.map(q=>[q.source,q.index,q.at,q.digest,!!q.refusal,q.bodies?.length??0]),groups});
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
