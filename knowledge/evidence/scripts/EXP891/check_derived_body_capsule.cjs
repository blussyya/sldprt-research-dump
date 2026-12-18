'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {isDeepStrictEqual:equal}=require('node:util'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {Reader}=require('../EXP079/archive');

const START=6160,CAPSULE=6627,END=4278677,FINAL=4278808;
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

function context(b){
 const fields=[],classRows=[],documentRows=[];
 let at=START;
 function put(a,z,label){
  assert(a===at&&z>a);fields.push([a,z,label]);at=z;
 }
 function cls(a,name){
  assert.equal(b.readUInt16LE(a),65535);
  assert.equal(b.readUInt16LE(a+2),1);
  const n=b.readUInt16LE(a+4),end=a+6+n;
  assert.equal(b.toString('ascii',a+6,end),name);
  put(a,end,'literalClass');
  classRows.push({at:a,name});return end;
 }
 function doc(a){
  assert.equal(b.readUInt32LE(a),0x003c0002);
  assert.equal(b.readUInt32LE(a+4),1);
  put(a,a+8,'contextPrefixUnknown');
  const r=new Reader(b,0);r.legacy=true;r.p=a+8;
  const config=r.str();assert.equal(config,'Défaut');
  put(a+8,r.p,'contextConfiguration');
  documentRows.push({at:a+8,end:r.p,configuration:config});
  return r.p;
 }
 const src=cls(cls(cls(START,'moSolidRef_w'),'moCompSplitFeatBody_c'),'moContextUnitComponent_c');
 const de=doc(src);
 put(de,6321,'contextTailUnknown');
 const tag=cls(cls(6321,'moBodyFeatRef_w'),'moCompBodyFeature_c');
 assert.equal(b.readUInt16LE(tag),0x816d);
 put(tag,tag+2,'contextClassTag');
 const ee=doc(tag+2);
 assert(b.subarray(src,de).equals(b.subarray(tag+2,ee)));
 put(ee,CAPSULE,'componentTailUnknown');
 at=END;
 put(END,END+2,'postCapsuleFlagUnknown');
 assert.equal(b.readUInt16LE(END+2),226);
 put(END+2,END+4,'documentIndexWord');
 const m=Array.from({length:9},(_,i)=>b.readDoubleLE(END+4+8*i));
 assert.deepEqual(m,[1,0,0,0,1,0,0,0,1]);
 put(END+4,END+76,'identityRotation');
 put(END+76,END+80,'translationFlagUnknown');
 const t=Array.from({length:3},(_,i)=>b.readDoubleLE(END+80+8*i));
 assert.deepEqual(t,[0,0,0]);
 put(END+80,END+104,'zeroTranslation');
 put(END+104,END+108,'scaleFlagUnknown');
 assert.equal(b.readDoubleLE(END+108),1);
 put(END+108,END+116,'oneScalar');
 put(END+116,FINAL,'postPlacementTailUnknown');
 assert.equal(b.length,FINAL);
 return {classRows,documentRows,observedContextClass:365,fields};
}

for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),sha=hash(raw);
 if(!sha.startsWith('f666f342'))continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 assert.equal(map.version,6000);
 const X=P.streams(raw),S=Buffer.from(X['Config-0-ResolvedFeatures']);
 const partition=Buffer.from(X['Config-0-Partition']);
 assert(alternate(raw,map,17).equals(S));
 const native=Buffer.from(P.sections(partition,0).out[0].body);
 const checked=P.sections(S,CAPSULE).out;
 assert.equal(checked.length,1);
 assert.equal(checked[0].kind,'plain');
 const cached=Buffer.from(checked[0].body);
 assert.equal(CAPSULE+4+S.readUInt32LE(CAPSULE),END);
 assert.equal(cached.length,4905561);
 const A=XT.parse(native,true),B=XT.parse(cached,true);
 for(const x of [A,B])assert(!x.error&&topology(x).errors.length===0);
 assert.deepEqual(attrs(A),{2:{LAST_BODY_MODIFYING_FEATURE_ID:21,ATOM_ID_2001:101}});
 assert.deepEqual(attrs(B),{1:{LAST_BODY_MODIFYING_FEATURE_ID:5555,ATOM_ID_2001:696}});
 const M=build(A),N=build(B);
 assert(M.bodies.length===1&&N.bodies.length===1);
 const vertices=match(M.vertices.values(),N.vertices.values(),x=>[x.p,x.tolerance]);
 const edges=match(M.edges.values(),N.edges.values(),({id,...x})=>x,({id,displayId,...x})=>x);
 const faces=match(M.faces,N.faces,({id,body,...x})=>x,({id,body,displayId,...x})=>x);
 assert.deepEqual([vertices.exact,edges.exact,faces.exact],[1071,1810,732]);
 assert.equal(edges.shiftedGeometry,0);
 assert.equal(faces.shiftedGeometry,0);
 const wrongTranslation=[...M.vertices.values()].filter(v=>{
   const B=N.vertices.get(v.id);return Math.hypot(B.p[0]+1e-6-v.p[0],B.p[1]-v.p[1],B.p[2]-v.p[2])<=1e-9;
 }).length;
 assert.equal(wrongTranslation,0);
 const r=context(S);
 assert(!native.equals(cached)&&A.nodes.length!==B.nodes.length);
 console.log(JSON.stringify({file:sha,version:map.version,stream:17,capsule:{offset:CAPSULE,end:END,expanded:cached.length},
   final:{expanded:native.length,sha256:hash(native),nodes:A.nodes.length,attrs:attrs(A)},
   embedded:{sha256:hash(cached),nodes:B.nodes.length,attrs:attrs(B)},
   exact:{vertices,edges,faces},wrongTranslationAt1nm:wrongTranslation,...r},null,2));
 process.exit(0);
}
throw Error('fixture f666f342 is missing');
