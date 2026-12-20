'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,ROOT]=process.argv.slice(2);
const P=require(path.resolve(R,'src/parasolid/partition')),O=require(path.resolve(R,'src/container/ole')),
      X=require(path.resolve(R,'src/parasolid/xt')),H=require(path.resolve(R,'src/container/history'));
const wanted=new Set(['ab35db15','77b81e1c','3a1007ea']);
const allowed=/^(?:Header|History|Definition|CMgr|CMgrHdr|Config-0|Config-0-Body|Default)$/i;
const decl=s=>Buffer.concat([Buffer.from([255,255,1,0,s.length,0]),Buffer.from(s)]);
const names=['moConfigurationMgr_c','moPartConfiguration_c','moNodeName_c'];
const fixed=names.map(decl);
function once(b,sub){
 const x=b.indexOf(sub);assert.ok(x>=0&&b.indexOf(sub,x+1)<0);return x;
}
function str(b,p,wide){
 const m=wide?3:0;
 if(wide)assert.equal(b.subarray(p,p+3).toString('hex'),'fffeff');
 const l=b[p+m], z=p+m+1+l*(wide?2:1);
 assert.ok(l>0&&l<255&&z<=b.length);
 return [z,b.toString(wide?'utf16le':'latin1',p+m+1,z)];
}
function ints(b,z){
 return [0,4,8].map(d=>b.readUInt32LE(z+d));
}
function typedIdentity(b,embedded,wide){
 const mgr=once(b,fixed[0]), part=once(b,fixed[1]);
 const mr=mgr+fixed[0].length, pr=part+fixed[1].length;
 assert.ok(part>mr);
 let p;
 if(embedded){
  assert.equal(b.readUInt16LE(mr),b.readUInt16LE(pr));
  assert.equal(b.readUInt16LE(mr),0x803b);
  assert.ok(once(b,fixed[2])<mgr);
  const [z] = str(b,mr+2,true);assert.ok(z<part);
  p=pr+2;
 }else{
  assert.ok(b.subarray(pr,pr+fixed[2].length).equals(fixed[2]));
  p=pr+fixed[2].length;
 }
 const [z,name]=str(b,p,wide),words=ints(b,z),neg=[];
 for(const d of [-4,-2,2,4]){
  try{const [q,s]=str(b,p+d,wide);neg.push(s===name&&q===z);}catch{neg.push(false);}
 }
 assert.ok(neg.every(x=>!x));
 return {mgr,part,at:p,end:z,words,shifted:neg,name};
}
function bytes(v,big){
 const b=Buffer.alloc(4);b[big?'writeInt32BE':'writeInt32LE'](v);return b;
}
function find(b,k){const x=[];for(let i=b.indexOf(k);i>=0;i=b.indexOf(k,i+1))x.push(i);return x;}
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex'),short=h.slice(0,8);
 if(!wanted.delete(short))continue;
 const a=O.read(raw),dir=a.entries.filter(e=>e.type===2),streams=new Map();
 for(const e of dir)if(allowed.test(e.name)){
  assert.ok(!streams.has(e.name));streams.set(e.name,Buffer.from(a.stream(e)));
 }
 const hs=H.saved(dir.map(e=>e.name),n=>{assert.equal(n,'History');return streams.get(n);});
 const code=hs.version??hs.history.at(-1)?.version;assert.equal(code,{'ab35db15':629,'3a1007ea':1500,'77b81e1c':1950}[short]);
 const legacy=short==='ab35db15', id=typedIdentity(streams.get(legacy?'Definition':'CMgr'),legacy,short!=='3a1007ea');
 const {name,...config}=id;
 const sources=Object.fromEntries([...streams].filter(([k])=>k==='Default'||/^Config-\d+-Body$/.test(k)));
 const native=P.legacyBody(sources), faceIds=[],bodyAttrs=[];
 let summary=null;
 if(native){
  const b=sources[native.name],g=X.parse(native.inner,true);
  assert.ok(!g.error&&g.terminated&&g.consumed===g.total);
  assert.equal(b.readUInt32LE(0),b.length-4);
  const bad=Buffer.from(b);bad.writeUInt32LE(b.length-5,0);
  assert.equal(P.legacyBody({[native.name]:bad}),null);
  assert.equal(P.legacyBody({[native.name]:b.subarray(0,-1)}),null);
  assert.equal(P.legacyBody({[native.name]:b.subarray(2)}),null);
  const N=new Map(g.nodes.map(n=>[n.index,n]));
  const scope=[...streams].filter(([k])=>k!==native.name);
  function typedMatches(vals){
   return scope.map(([k,b])=>[k,vals.map(v=>[find(b,bytes(v,false)),find(b,bytes(v,true))])]);
  }
  for(const n of g.nodes.filter(n=>n.type===81)){
   const kind=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
   const field=n.values.fields.flatMap(i=>N.get(i)?.type===82?N.get(i).values.values:[]);
   if(N.get(n.values.owner)?.type===12)bodyAttrs.push({kind,words:field.length,streams:typedMatches(field)});
   if(N.get(n.values.owner)?.type===14&&kind==='FACE_ID')faceIds.push(...field);
  }
  if(faceIds.length)assert.ok(typedMatches(faceIds).every(([,vs])=>vs.every(v=>v.every(a=>a.length===0))));
  summary={kind:native.kind,stream:native.name===name?'sameNamedRoot':'sameNumberedBody',
           compressedOrBare:[4,b.length],expanded:native.inner.length,body:g.nodes.filter(n=>n.type===12).length,
           faces:g.nodes.filter(n=>n.type===14).length,edges:g.nodes.filter(n=>n.type===16).length,
           vertices:g.nodes.filter(n=>n.type===18).length,legacyFaceWords:faceIds.length,
           rootNameInBody:Buffer.from(native.inner).includes(Buffer.from(name))||
                Buffer.from(native.inner).includes(Buffer.from(name,'utf16le')),bodyAttrs};
 }
 const numericDirectory=dir.filter(e=>/^Config-\d+(?:-(?:Partition|Body))?$/i.test(e.name)).map(e=>e.name);
 const oldHeaders=dir.filter(e=>/^CMgrHdr2?$|^Features(?:__ZLB)?$|^Header2$/i.test(e.name)).map(e=>e.name);
 assert.equal(legacy?config.words[2]:0,legacy?0xffffffff:0);
 if(legacy){assert.equal(native?.name,name);assert.deepEqual(numericDirectory,[]);}
 else assert.equal(config.words[2],0);
 out.push({h,code,scope:legacy?'embeddedDefinition':'standaloneCMgr',config,numericDirectory,oldHeaders,summary});
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.code-b.code)));
