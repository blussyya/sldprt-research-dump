'use strict';

const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const H=require(R+'/src/container/history'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex'),txt=x=>Array.isArray(x)?x.join(''):x;
const decl=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
const cls=decl('faceRadiusObject_c'),sideClass=decl('moFromSktEnt3IntSurfIdRep_c');
const release=Buffer.from('ffff000003ffffffff00000000000080bf','hex');
const cases=new Map([
 ['543861c928eabfda0949d4ae21430815e4e33ecc7d83fee20178b3505e73201a',
  {code:13000,rf:'cba0bed3dc1b7bece834728e7a8f2da61b64278f503e24329668bb8c1b31f2fe',stream:9,config:0,lit:112879}],
]);
const all=[];
for(const name of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(ROOT,name)),h=sha(raw),w=cases.get(h);if(!w)continue;cases.delete(h);
 const A=L.archive(raw),r=A.exact('Config-'+w.config+'-Partition')??(w.config===0?A.exact('Partition'):null);
 assert(r&&/^(?:Contents\/)?(?:Partition|Config-\d+-Partition)$/i.test(r));
 const OLE=Z.isOLE2(raw)?O.read(raw):null,entries=OLE?OLE.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 const RF=new RegExp('^(?:Contents/)?Config-'+w.config+'-ResolvedFeatures$','i');
 function read(e){
  if(OLE)return Buffer.from(OLE.stream(e));
  assert(e.size<=64*1024*1024);
  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
  return b;
 }
 const hh=H.saved(entries.map(e=>e.name),n=>{assert(/^(?:Contents\/)?History$/i.test(n));return read(entries.find(x=>x.name===n));});
 assert.equal(hh.version??hh.history.at(-1)?.version,w.code);
 const [f]=entries.filter(x=>RF.test(x.name));assert(f);
 assert.equal(OLE?OLE.entries.indexOf(f):entries.indexOf(f),w.stream);
 const b=read(f);assert.equal(sha(b),w.rf);
 const a=b.indexOf(cls);
 assert.equal(a,w.lit);assert.equal(b.indexOf(cls,a+1),-1);
 const end=a+cls.length,releaseAt=end+18;
 assert(b.subarray(releaseAt,releaseAt+release.length).equals(release));
 assert.equal(b.readUInt32LE(releaseAt+31),w.code);
 function tup(q,j=0){
  return {header:[0,2,4,6].map(d=>b.readUInt16LE(q+d)),
   key:[8,12].map(d=>b.readUInt32LE(q+d)),leaf:[16,20,24].map(d=>b.readInt32LE(q+d+j))};
 }
 const bounded=a-68,src=tup(bounded);
 assert(src.header[1]===0&&src.header[0]>=0x8000&&src.header[2]>=0x8000&&src.header[3]>0);
 assert.deepEqual(src.leaf,[1,0,0]);
 const shiftedFrame=[-4,-2,2,4].map(d=>{
  const t=tup(bounded+d);return t.header.every((x,i)=>x===src.header[i])&&t.key.every((x,i)=>x===src.key[i]);
 });
 assert(!shiftedFrame.some(Boolean));
 const old=b.indexOf(sideClass);
 const oldShort=tup(old-28);
 const after=old+sideClass.length;
 const sideKey=[6,10].map(q=>b.readUInt32LE(after+q)),sideWords=[14,18,22].map(q=>b.readInt32LE(after+q));
 assert(old>0&&old+sideClass.length<bounded&&oldShort.header.every((x,i)=>x===src.header[i]));
 assert.deepEqual(oldShort.key,src.key);assert.deepEqual(oldShort.leaf,[0,0,0]);
 assert.deepEqual(sideKey,src.key);
 const ZS=P.sections(A.read(r),0,{inflate:inflateSync,inflateRaw:inflateRawSync});
 assert(!ZS.error);
 const n=ZS.out.findIndex(x=>x.kind==='partition'), section=ZS.out[n];assert(section);
 const bytes=Buffer.from(section.body),parsed=X.parse(bytes,true);
 assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
 function scan(nodes,state){
  const N=new Map(nodes.map(q=>[q.index,q])),matches=[], shifted=[0,0,0,0];
  function body(face){
   const owners=new Set([face.values.shell,face.values.front_shell].map(q=>N.get(q)?.values.body)
       .filter(q=>N.get(q)?.name==='BODY'));
   return owners.size===1?owners.values().next().value:null;
  }
  for(const x of nodes){
   if(x.type!==81)continue;
   const face=N.get(x.values.owner);
   const tag=txt(N.get(N.get(x.values.definition)?.values.identifier)?.values.string);
   const ws=Array.from(N.get(x.values.fields?.[2])?.values.values??[]);
   if(face?.name!=='FACE'||tag!=='FACE_ID_2001'||ws.length!==7||ws[3]!==0||
         ws[1]!==src.key[0]||(ws[2]>>>0)!==src.key[1])continue;
   const w=ws.slice(4),shape=N.get(face.values.surface)?.name??null;
   const atom=body(face);assert(atom!==null);
   matches.push({type:ws[0],words:w,face:face.index,body:atom,shape,
    width:[1,2,3].map(n=>w.slice(0,n).every((x,i)=>x===src.leaf[i])),
    sideLiteral:ws[0]===83&&w.every((x,i)=>x===sideWords[i]),zeroShort:w.every((x,i)=>x===oldShort.leaf[i])});
   for(const [i,d] of [-4,-2,2,4].entries())
    if(w.every((v,j)=>v===tup(bounded,d).leaf[j]))shifted[i]++;
  }
  matches.sort((p,q)=>p.type-q.type||p.face-q.face||p.body-q.body);
  return {state,matches,shifted};
 }
 const replay=[scan(parsed.nodes,'primary')];
 if(ZS.out[n+1]?.kind==='deltas'){
  const staging=[];
  const d=delta(Buffer.from(ZS.out[n+1].body),{bytes,parsed},X,(s,N)=>staging.push(scan([...N.values()],s.id)));
  assert(!d.error&&!Object.keys(d.mismatch??{}).length);replay.push(...staging);
 }
 const head=replay[0],main=head.matches.filter(m=>m.width[1]);
 assert.equal(main.length,1);assert(main[0].width[2]&&main[0].type===81&&main[0].face===288&&main[0].body===2);
 const activeMember=L.bodies(parsed).find(x=>x.ptr===main[0].body)?.member??null;
 assert.equal(activeMember,1);
 all.push({h,save:w.code,scope:w.config,stream:w.stream,sha:w.rf,rawSection:n,rawSectionDigest:sha(bytes),shiftedFrame,activeMember,
   literal:[a,end],releaseAt,bounded,src,earlier:{short:old-28,sideLiteral:old,shortLeaf:oldShort.leaf,sideWords},replay});
}
assert(!cases.size);
console.log(JSON.stringify(all));
