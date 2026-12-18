'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {isDeepStrictEqual:equal}=require('node:util'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');

const id=x=>x.id;
const hash=b=>createHash('sha256').update(b).digest('hex');

function attrs(x){
 const keys=new Map(x.nodes.map(n=>[n.index,n])),result={};
 for(const n of x.nodes.filter(n=>n.type===81)){
  const type=keys.get(keys.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(type))continue;
  const v=n.values.fields.flatMap(i=>keys.get(i)?.type===82?Array.from(keys.get(i).values.values):[]);
  if(v.length===1)(result[n.values.owner]??={})[type]=v[0];
 }
 return result;
}

function alternate(raw,map,stream){
 const a=[];
 for(const [x,y,k,s,u] of map.spans){
  if(s!==stream)continue;
  if(k==='stream'||k==='miniStream')a.push([u,raw.subarray(x,y)]);
  else if(k==='deflate')a.push([0,z.inflateRawSync(raw.subarray(x,y))]);
 }
 return Buffer.concat(a.sort((x,y)=>x[0]-y[0]).map(x=>x[1]));
}

function match(a,b,project,geometry=project){
 const A=Array.from(a).sort((a,b)=>id(a)-id(b)),B=Array.from(b).sort((a,b)=>id(a)-id(b));
 assert.equal(A.length,B.length);
 const pairs=A.filter((x,i)=>id(x)===id(B[i])&&equal(project(x),project(B[i]))).length;
 const shifted=A.filter((x,i)=>equal(geometry(x),geometry(B[(i+1)%B.length]))).length;
 assert.equal(pairs,A.length);
 return {exact:pairs,shiftedGeometry:shifted};
}

const T={
 '82981f2a:17':[6000,5573,4,535,1308,771],
 '92c393f4:17':[6000,4949,60,116,308,190],
 'f666f342:17':[6000,6627,4,732,1810,1071],
 '3b48d9c5:6':[10000,5970,68,24,62,36],
 '516a7dc5:6':[10000,5966,68,8,18,12],
 '516a7dc5:10':[10000,5982,68,8,18,12],
 'afc71d14:6':[10000,5966,68,24,62,36],
 'afc71d14:10':[10000,5982,68,24,62,36],
 '316fc38a:9':[19000,7561,4,535,1308,771],
};
const I=[1,0,0,0,1,0,0,0,1],sourceCopies=new Map(),rows=[];
const topologyOf=M=>[
 [...M.vertices.values()].map(({id,...r})=>[id,r]).sort((a,b)=>a[0]-b[0]),
 [...M.edges.values()].map(({id,...r})=>[id,r]).sort((a,b)=>a[0]-b[0]),
 M.faces.map(({id,body,...r})=>[id,r]).sort((a,b)=>a[0]-b[0]),
];

for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),sha=hash(raw),prefix=sha.slice(0,8);
 const choices=Object.entries(T).filter(([k])=>k.startsWith(prefix+':'));
 if(!choices.length)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 const X=P.streams(raw);
 for(const [key,[version,at,delta,nf,ne,nv]] of choices){
  assert.equal(version,map.version);
  const stream=Number(key.split(':')[1]),S=alternate(raw,map,stream);
  const matching=Object.keys(X).filter(k=>k.endsWith('ResolvedFeatures')&&S.equals(Buffer.from(X[k])));
  assert.equal(matching.length,1);
  const name=matching[0],native=Buffer.from(P.sections(X[name.replace(/ResolvedFeatures$/,'Partition')],0).out[0].body);
  const C=P.sections(S,at).out;
  assert.equal(C.length,1);assert.equal(C[0].kind,'plain');
  const cached=Buffer.from(C[0].body),tail=at+4+S.readUInt32LE(at),rot=tail+delta;
  assert.notEqual(hash(native),hash(cached));
  const A=XT.parse(native,true),B=XT.parse(cached,true);
  for(const x of [A,B])assert(!x.error&&topology(x).errors.length===0);
  const M=build(A),N=build(B);
  assert(M.bodies.length===1&&N.bodies.length===1);
  const v=match(M.vertices.values(),N.vertices.values(),q=>[q.p,q.tolerance]);
  const e=match(M.edges.values(),N.edges.values(),({id,...q})=>q,({id,displayId,...q})=>q);
  const f=match(M.faces,N.faces,({id,body,...q})=>q,({id,body,displayId,...q})=>q);
  assert.deepEqual([f.exact,e.exact,v.exact],[nf,ne,nv]);
  assert.equal(e.shiftedGeometry,0);assert.equal(f.shiftedGeometry,0);
  assert.deepEqual(I.map((_,j)=>S.readDoubleLE(rot+8*j)),I);
  for(const d of [-1,1])assert(!equal(I.map((_,j)=>S.readDoubleLE(rot+d+8*j)),I));
  assert.equal(S.readUInt32LE(rot+72),1);
  assert.equal(S.readUInt32LE(rot+100),0);
  assert.equal(S.readDoubleLE(rot+104),1);
  assert.deepEqual([S.readDoubleLE(rot+84),S.readDoubleLE(rot+92)],[0,0]);
  assert.equal(S.readDoubleLE(rot+76),prefix==='92c393f4'?4.883050316e-315:0);
  const wrong=[...M.vertices.values()].filter(v=>{
   const q=N.vertices.get(v.id);return Math.hypot(q.p[0]+1e-6-v.p[0],q.p[1]-v.p[1],q.p[2]-v.p[2])<=1e-9;
  }).length;
  assert.equal(wrong,0);
  if(prefix==='82981f2a'||prefix==='316fc38a')sourceCopies.set(prefix,topologyOf(N));
  rows.push({file:sha,version,stream,offset:at,end:tail,expanded:cached.length,
   finalNative:{sha256:hash(native),attrs:attrs(A)},embedded:{sha256:hash(cached),attrs:attrs(B)},
   matches:{faces:f.exact,edges:e.exact,vertices:v.exact},wrongTranslation1umAt1nm:wrong,
   rotationAfterCapsule:delta,numBytesAfterCapsule:S.length-tail,
   nonzeroLowWordAtRotationPlus76:S.readUInt32LE(rot+76)!==0,
   fields:[[rot,rot+72,'identityMatrix'],[rot+72,rot+76,'placementFlagUnknown'],
    [rot+76,rot+84,prefix==='92c393f4'?'firstTranslationWordUnknown':'firstZeroF64'],
    [rot+84,rot+100,'twoZeroF64'],[rot+100,rot+104,'scaleFlagUnknown'],[rot+104,rot+112,'oneScalar']]});
 }
}
assert.equal(rows.length,9);
const shared=equal(sourceCopies.get('82981f2a'),sourceCopies.get('316fc38a'));
assert(shared);
const totals=rows.reduce((a,r)=>Object.fromEntries(Object.entries(a).map(([k,n])=>[k,n+r.matches[k]])),
 {faces:0,edges:0,vertices:0});
assert.deepEqual(totals,{faces:2006,edges:4956,vertices:2935});
console.log(JSON.stringify({totals,olderLaterCopyExact:shared,rows:rows.sort((a,b)=>
 a.file.localeCompare(b.file)||a.stream-b.stream)},null,2));
