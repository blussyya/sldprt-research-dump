'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{isDeepStrictEqual:equal}=require('node:util');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {owner}=require('../EXP812/check_native_stop_fillet.cjs');
const {delta}=require('../EXP659/delta_with_forks.cjs');

const I=[1,0,0,0,1,0,0,0,1],T=1e-9;
const d=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const hash=b=>createHash('sha256').update(b).digest('hex');
const atom=101,sourceOwner=17,resultAtom=104,resultOwner=38,sourceState=1208,targetState=1207;
const local='Config-0-FeatureBodies/LocalBodies',native='Contents/Config-0-Partition',archive='Contents/Config-0-ResolvedFeatures';

function alternate(raw,map,name){
 const stream=map.streams.findIndex(s=>s.name===name),parts=[];
 assert(stream>=0);
 for(const [a,b,k,i,j]of map.spans){
  if(i!==stream)continue;
  if(k==='stream'||k==='miniStream')parts.push([j,raw.subarray(a,b)]);
  else if(k==='deflate')parts.push([0,z.inflateRawSync(raw.subarray(a,b))]);
 }
 return Buffer.concat(parts.sort((a,b)=>a[0]-b[0]).map(q=>q[1]));
}
function body(parsed,id){
 const M=build(parsed),F=M.faces.filter(f=>f.body===id);
 const E=[...new Set(F.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))))].map(e=>M.edges.get(e));
 const V=[...new Set(E.flatMap(e=>e?.v??[]))].filter(Boolean).map(v=>M.vertices.get(v));
 return {F,E,V};
}
function one(parsed,tag,feature){
 assert(!parsed.error&&topology(parsed).errors.length===0);
 const ids=[...owner(parsed)].filter(([,x])=>x.ATOM_ID_2001===tag&&x.LAST_BODY_MODIFYING_FEATURE_ID===feature);
 assert.equal(ids.length,1);
 return {id:ids[0][0],model:body(parsed,ids[0][0])};
}
function literals(b,a,type){
 const n=Buffer.byteLength(type);
 assert.equal(b.readUInt16LE(a),65535);
 assert.equal(b.readUInt16LE(a+2),1);
 assert.equal(b.readUInt16LE(a+4),n);
 assert.equal(b.toString('ascii',a+6,a+6+n),type);
 return a+6+n;
}
function fields(b){
 const data=20922,component=20964,atomWord=20996,rot=21206,trans=21286;
 const endData=literals(b,data,'moMoveCopyBodyData_c'),endComponent=literals(b,component,'moCompSolidBody_c');
 assert(endData===20948&&endComponent+9===atomWord);
 assert(b.readUInt32LE(atomWord)===atom&&b.readUInt32LE(atomWord+4)===atom);
 assert(b.readUInt32LE(19579)===resultOwner);
 assert(b.readUInt32LE(21080)===sourceOwner&&b.readUInt32LE(21160)===sourceOwner);
 assert.deepEqual(I.map((_,i)=>b.readDoubleLE(rot+i*8)),I);
 assert.deepEqual([0,1,2].map(i=>b.readDoubleLE(trans+i*8)),[0,0,0]);
 assert.equal(b.readDoubleLE(trans+24),1);
 assert.equal(b.readUInt32LE(20812),resultAtom);
 return {archiveStart:data,componentAt:component,sourceAtomAt:atomWord,resultAtomAt:20812,rotationAt:rot,translationAt:trans,
    fields:[[20812,20816,'outputAtomWord'],[data,endData,'copyDataClass'],[component,endComponent,'solidComponentClass'],
    [atomWord,atomWord+8,'pairedSourceAtom'],[rot,rot+72,'identityRotation'],[trans,trans+24,'zeroTranslation'],
    [trans+24,trans+32,'oneScalar']]};
}

for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=hash(raw);
 if(!file.startsWith('51065319'))continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 assert.equal(map.version,10000);
 const checked=fields(Buffer.from(S[archive]));
 for(const k of [local,native,archive])assert(alternate(raw,map,k).equals(Buffer.from(S[k])));
 const L=P.sections(S[local],36),R=P.sections(S[native],0);
 assert(!L.error&&!R.error&&L.out.length===1&&R.out[0].kind==='partition'&&R.out[1].kind==='deltas');
 const src=one(XT.parse(L.out[0].body,true),atom,sourceOwner),base=Buffer.from(R.out[0].body),parsed=XT.parse(base,true);
 let out=null,olderNative=null;
 const replay=delta(Buffer.from(R.out[1].body),{bytes:base,parsed},XT,(g,live)=>{
  if(g.id!==targetState&&g.id!==sourceState)return;
  const x={...parsed,nodes:[...live.values()]};
  if(g.id===targetState)out=one(x,resultAtom,resultOwner);
  if(g.id===sourceState){
   const A=owner(x);
   olderNative=[...A.values()].filter(q=>q.ATOM_ID_2001).map(q=>[q.ATOM_ID_2001,q.LAST_BODY_MODIFYING_FEATURE_ID]);
  }
 });
 assert(!replay.error&&Object.keys(replay.mismatch??{}).length===0);
 assert.deepEqual(olderNative,[[103,36]]);
 const A=src.model,B=out.model,C=build(parsed);
 const sourceVertices=new Map(A.V.map(v=>[v.id,v]));
 const sourceEdges=new Map(A.E.map(e=>[e.id,e]));
 const sourceFaces=new Map(A.F.map(f=>[f.id,[f.surface,f.sameSense,f.loops]]));
 const exact=[B.V.filter(v=>equal(v,sourceVertices.get(v.id))).length,
              B.E.filter(e=>equal(e,sourceEdges.get(e.id))).length,
              B.F.filter(f=>equal([f.surface,f.sameSense,f.loops],sourceFaces.get(f.id))).length];
 assert.deepEqual(exact,[12,18,8]);
 assert.deepEqual(exact,[A.V.length,A.E.length,A.F.length]);
 assert.deepEqual(exact,[B.V.length,B.E.length,B.F.length]);
 const displaced=B.V.filter(v=>d(v.p.map((q,i)=>i===0?q+1e-6:q),sourceVertices.get(v.id).p)<=T).length;
 const final=B.V.filter(v=>[...C.vertices.values()].some(q=>d(q.p,v.p)<=T)).length;
 assert.equal(displaced,0);assert.equal(final,0);
 console.log(JSON.stringify({file,version:map.version,stream:map.streams.findIndex(s=>s.name===archive),
   source:{stream:local,offset:36,body:src.id,atom,owner:sourceOwner,bodySHA256:hash(L.out[0].body)},
   result:{state:targetState,body:out.id,atom:resultAtom,owner:resultOwner},olderNative:{state:sourceState,atomOwners:olderNative},
   exact:{vertices:exact[0],edges:exact[1],faces:exact[2]},shiftedVertexMatchesAt1nm:displaced,
   finalVertexMatchesAt1nm:final,...checked},null,2));
 process.exit(0);
}
throw Error('fixture 51065319 not found');
