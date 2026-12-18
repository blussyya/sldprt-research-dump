'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [root,maps,reader,evidence]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {owner}=require('../EXP812/check_native_stop_fillet.cjs');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-12;
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),dx=(a,b)=>a.map((x,i)=>x-b[i]);
const input=new Map(JSON.parse(fs.readFileSync(evidence)).map(x=>[x.file,x]));

function mat(b,w){
 return Array.from({length:3},(_,j)=>Array.from({length:3},(_,i)=>b.readDoubleLE(w+8*(3*j+i))));
}
function alternate(raw,map,id){
 const a=[];
 for(const [x,y,k,stream,u] of map.spans){
  if(stream!==id)continue;
  if(k==='stream'||k==='miniStream')a.push([u,raw.subarray(x,y)]);
  else if(k==='deflate')a.push([0,z.inflateRawSync(raw.subarray(x,y))]);
 }
 return Buffer.concat(a.sort((x,y)=>x[0]-y[0]).map(x=>x[1]));
}
function caseAt(b,at,id){
 const M=mat(b,at);
 const t=Array.from({length:3},(_,j)=>b.readDoubleLE(at+72+8*j));
 const normal=M.map(v=>v[2]),origin=M.map(v=>-dot(v,t));
 return {id,at,normal,origin,signed:[],opposite:[],shifted:[]};
}
function planeMatch(f,Q,sign,shift){
 const S=f.surface;
 if(S.type!=='plane'||Math.abs(dot(Q.normal,S.n))<1-A)return null;
 const x=Q.origin.map((v,i)=>sign*v+shift*Q.normal[i]);
 const e=Math.abs(dot(dx(x,S.p),S.n));
 return e<=T?e:null;
}

const out=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),sha=createHash('sha256').update(raw).digest('hex'),rec=input.get(sha);
 if(!rec)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 assert.equal(map.version,rec.version);
 const nameRF=map.streams[rec.stream].name,S=P.streams(raw),b=Buffer.from(S[nameRF]);
 assert(alternate(raw,map,rec.stream).equals(b));
 const np=S[nameRF.replace('-ResolvedFeatures','-Partition')],sec=P.sections(np,0);
 assert(!sec.error);
 const cases=rec.role==='facePlane'?[caseAt(b,rec.rotationAt,null)]:rec.records.map(x=>caseAt(b,x.rotationAt,x.id));
 let states=0,statesWithFeature=0;
 const seen=new Set();
 function visit(state,parsed){
  assert(!parsed.error&&topology(parsed).errors.length===0);
  const a=owner(parsed),M=build(parsed);
  states++;
  if([...a.values()].some(x=>x.LAST_BODY_MODIFYING_FEATURE_ID===rec.feature))statesWithFeature++;
  for(const q of cases){
   for(const f of M.faces){
    for(const [key,sign,shift]of [['signed',1,0],['opposite',-1,0],['shifted',1,1e-6]]){
     const e=planeMatch(f,q,sign,shift);
     if(e===null)continue;
     q[key].push({state,face:f.id,bodyAtom:a.get(f.body)?.ATOM_ID_2001??null,
                   lastModifier:a.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID??null,errorMetres:e});
    }
   }
  }
 }
 for(const [i,s]of sec.out.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
  visit('saved:'+i,parsed);
  if(sec.out[i+1]?.kind==='deltas'){
   const t=delta(Buffer.from(sec.out[i+1].body),{bytes,parsed},XT,(g,live)=>{
    if(!seen.has(g.id)){seen.add(g.id);visit(g.id,{...parsed,nodes:[...live.values()]});}
   });
   assert(!t.error&&Object.keys(t.mismatch??{}).length===0);
  }
 }
 const simple=cases.map(({id,at,signed,opposite,shifted})=>({id,at,signed,opposite,shifted}));
 if(rec.role==='moveCopyDatums'){
  assert.equal(simple.length,5);
  const other=simple.filter((_,j)=>j!==3),last=simple[3],isFirst=sha.startsWith('0132519a');
  assert(other.every(q=>q.signed.length===0));
  assert.equal(statesWithFeature,0);
  assert.equal(last.signed.length,isFirst?30:22);
  assert.equal(last.opposite.length,0);
  assert.equal(last.shifted.length,0);
  assert.deepEqual([...new Set(last.signed.map(x=>x.face))].sort((a,b)=>a-b),isFirst?[43,237]:[33,611]);
 }else{
  const [q]=simple;
  assert.equal(q.signed.length,3);
  assert(q.signed.every(x=>x.face===83));
  assert.equal(q.opposite.length,3);
  assert(q.opposite.every(x=>x.face===79));
  assert.equal(q.shifted.length,0);
 }
 out.push({file:sha,version:rec.version,stream:rec.stream,states,statesWithFeature,cases:simple});
}
assert.equal(out.length,input.size);
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)),null,2));
