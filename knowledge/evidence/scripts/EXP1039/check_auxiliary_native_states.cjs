'use strict';
// EXP-1039. Compare auxiliary native sections without reading display streams.
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const [reader,root,targets]=process.argv.slice(2).map(x=>path.resolve(x));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const P=require(reader+'/src/parasolid/partition'), XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const all=JSON.parse(fs.readFileSync(targets)).auxiliary;
const want=new Map(),out=[];
for(const a of all){if(!want.has(a[0]))want.set(a[0],[]);want.get(a[0]).push(a);}
const sha=b=>createHash('sha256').update(b).digest('hex');
const counts=A=>Object.fromEntries([...A.reduce((c,x)=>(c.set(x,(c.get(x)??0)+1),c),new Map())].sort((a,b)=>a[0].localeCompare(b[0])));
function clean(x){
 if(typeof x==='number')return x===0?0:x;
 if(typeof x!=='object'||x===null)return x;
 if(Array.isArray(x))return x.map(clean);
 if(ArrayBuffer.isView(x))return [...x].map(clean);
 return Object.fromEntries(Object.entries(x).filter(([k])=>k!=='node'&&k!=='id').sort((a,b)=>a[0].localeCompare(b[0])).map(([k,v])=>[k,clean(v)]));
}
function fingerprint(parsed){
 const M=build(parsed);
 const faces=M.faces.map(f=>{
  const loops=f.loops.map(L=>L.coedges.map(a=>{
   const e=M.edges.get(a.edge),v=(e.v??[]).map(i=>M.vertices.get(i)?.p??null).map(p=>JSON.stringify(clean(p))).sort();
   return JSON.stringify([clean(e.curve),v]);
  }).sort()).map(x=>JSON.stringify(x)).sort();
  return JSON.stringify([clean(f.surface),loops]);
 }).sort();
 const vertices=[...M.vertices.values()].map(x=>x.p);
 const box=vertices.length?[0,1,2].map(i=>[Math.min(...vertices.map(x=>x[i])),Math.max(...vertices.map(x=>x[i]))]):null;
 const descriptors=parsed.nodes.map(n=>[n.type,n.index,clean(n.values)]);
 const detail={nodeValues:sha(JSON.stringify(descriptors)),nodeCount:descriptors.length,boxed:box!==null};
 return {faces:faces.length,surfaces:counts(M.faces.map(x=>x.surface.type)),fingerprint:sha(JSON.stringify(faces)),bodies:M.bodies.length,box,detail};
}
for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,n)),h=sha(raw),id=h.slice(0,8),R=want.get(id);
 if(!R)continue;
 want.delete(id);
 const S=P.streams(raw,codec),N=Object.fromEntries(Object.entries(S).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const q=P.extractPrimary(raw,N,codec),primary=P.assemble(N,q.name,codec,{});
 const states=[];
 for(const name of Object.keys(N).filter(k=>/Config-\d+-Partition$/.test(k))){
  const sections=P.sections(N[name],0,codec).out;
  for(const [j,s]of sections.entries()){
   if(s.kind!=='partition')continue;
   const base=Buffer.from(s.body),model=XT.parse(base,true);
   assert(!model.error);
   states.push({name,stage:j+':head',...fingerprint(model)});
   if(sections[j+1]?.kind!=='deltas')continue;
   const more=delta(Buffer.from(sections[j+1].body),{bytes:base,parsed:model},XT,(g,live)=>{
    states.push({name,stage:j+':'+g.id,...fingerprint({...model,nodes:[...live.values()]})});
   });
   assert(!more.error);
  }
 }
 const aux=[];
 for(const [,name,a,b,len,count]of R){
  const stream=Buffer.from(N[name]),p=stream.subarray(a,b),section=P.sections(p,0,codec);
  assert(!section.error&&section.out.length===1);
  const raw=Buffer.from(section.out[0].body);
  assert.equal(raw.length,len);
  const parsed=XT.parse(raw,true);
  assert(!parsed.error);
  assert.equal(parsed.nodes.filter(x=>x.type===14).length,count);
  aux.push({name,a,b,len,expectedFaces:count,payload:sha(raw),frame:sha(p),...fingerprint(parsed)});
 }
 const f=fingerprint(primary.parsed);
 for(const a of aux){
  a.samePayload=aux.filter(x=>x!==a&&x.payload===a.payload).map(x=>[x.name,x.a]);
  a.sameNodes=aux.filter(x=>x!==a&&x.detail.nodeValues===a.detail.nodeValues).map(x=>[x.name,x.a]);
  a.sameExactFaceGraph=aux.filter(x=>x!==a&&x.fingerprint===a.fingerprint).map(x=>[x.name,x.a]);
  a.mainMatches=a.faces?states.filter(x=>x.fingerprint===a.fingerprint).map(({name,stage})=>[name,stage]):[];
  a.assembledMatch=a.faces>0&&a.fingerprint===f.fingerprint;
  a.vertexBoxMaxErrorMetres=a.box&&f.box?Math.max(...a.box.flatMap((v,i)=>v.map((x,j)=>Math.abs(x-f.box[i][j])))):null;
  delete a.box;
 }
 delete f.box;out.push({file:h,main:f,states:states.length,aux});
}
assert.equal(want.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)),null,1));
