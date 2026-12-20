'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC,JOIN,OVER,TP,TO]=process.argv.slice(2,10).map(x=>path.resolve(x));
const ranges=process.argv[10]==='--ranges';
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],counts={},families={},controls={
  shiftedNodeWitnesses:0,shiftedNodeMatches:0,oppositeEndianNodeWitnesses:0,oppositeEndianNodeMatches:0
};
const rangeHash=createHash('sha256');
function load(proof,offsets){
 const prior=new Map(JSON.parse(fs.readFileSync(proof)).frames.map(x=>[key(x.h,x.stream,x.frame),x]));
 const overlay=new Map(fs.readFileSync(offsets,'utf8').trimEnd().split('\n').filter(Boolean).map(line=>{
  const [h,i,j,slots]=JSON.parse(line),k=key(h,i,j),p=prior.get(k);
  assert(p&&sha(Buffer.from(line))===p.assignmentDigest&&slots.length===p.spans);
  assert(slots.every((s,m)=>s[0]<s[1]&&(!m||slots[m-1][1]<=s[0])));
  return [k,slots];
 }));
 assert(prior.size===289&&overlay.size===289);
 return [prior,overlay];
}
const [priorProof,geometry]=load(JOIN,OVER),[topologyProof,topology]=load(TP,TO);
for(const q of JSON.parse(fs.readFileSync(SC))) targets.set(q.h,[...(targets.get(q.h)??[]),q]);
function key(h,i,j){return h+':'+i+':'+j;}
function decode(b,r){
  assert(r.start>=0&&r.end<=b.length&&b.subarray(r.start+4,r.start+4+G.length).equals(G)
          &&r.start+4+b.readUInt32LE(r.start)===r.end);
  const tail=r.end-8;
  assert(b.subarray(tail,r.end).equals(Buffer.alloc(8)));
  let p=r.start+20,out=0;
  const chunks=[],pieces=[];
  while(p<tail){
    assert(p+8<=tail);
    const size=b.readUInt32LE(p),comp=b.readUInt32LE(p+4),e=p+8+comp;
    assert(comp&&e<=tail&&size+out<=r.bytes);
    const input=b.subarray(p+8,e);
    const dec=z.inflateSync(input,{maxOutputLength:Math.max(1,size),info:true});
    assert.equal(dec.engine.bytesWritten,input.length);
    assert.equal(dec.buffer.length,size);
    chunks.push([p,e,out,out+size]);
    pieces.push(dec.buffer);
    p=e;out+=size;
  }
  assert(p===tail&&out===r.bytes);
  assert.deepEqual(chunks,r.chunks);
  const bytes=Buffer.concat(pieces,out),parsed=P.sections(b.subarray(0,r.end),r.start,codec);
  assert(!parsed.error&&parsed.out.length===1&&parsed.out[0].kind==='plain');
  assert(bytes.equals(Buffer.from(parsed.out[0].body)));
  return bytes;
}
function inspect(b,g,r){
 const marks=[];
 let p=0;
 const bound=n=>assert(Number.isSafeInteger(n)&&n>=0&&p+n<=b.length);
 const mark=(a,z,label)=>{assert(a<z);marks.push([a,z,'xtSyntax.'+label]);};
 function read(n,label,fn){
  bound(n);
  const a=p,v=fn(p);p+=n;
  if(label)mark(a,p,label);
  return v;
 }
 const text=(n,l)=>read(n,n?l:null,j=>b.toString('latin1',j,j+n));
 const u8=l=>read(1,l,j=>b[j]), i16=l=>read(2,l,j=>b.readInt16BE(j)), i32=l=>read(4,l,j=>b.readInt32BE(j));
 function pointerAt(q,le=false){
  if(q<0||q+2>b.length)return null;
  const first=le?b.readInt16LE(q):b.readInt16BE(q);
  if(first>0)return [first-1,2];
  if(!first||q+4>b.length)return null;
  const h=le?b.readInt16LE(q+2):b.readInt16BE(q+2);
  return h>0?[h*32767-first-1,4]:null;
 }
 function ptr(l){
  const w=pointerAt(p);
  assert(w);
  if(l)mark(p,p+w[1],l);
  p+=w[1];
  return w;
 }
 function shortText(l){return text(u8(l+'Length'),l);}
 const magic=Buffer.from([80,83,0,0]);
 if(!b.subarray(0,4).equals(magic)){
  const tag=Buffer.from('**END_OF_HEADER');
  const marker=b.indexOf(tag),lf=b.indexOf(10,marker+tag.length);
  assert(marker>=0&&lf>=0&&b.subarray(lf+1,lf+5).equals(magic));
  p=marker;
  assert.equal(text(tag.length,'header.bannerEndMarker'),tag.toString());
  p=lf+1;
  bump(counts,'externalBannerFrames');
 }
 assert(Buffer.from(text(4,'header.neutralMagic'),'latin1').equals(magic));
 const desc=text(i16('header.descriptionLength'),'header.countedDescription');
 assert(desc===g.header.description&&/TRANSMIT FILE/.test(desc));
 const name=text(i32('header.schemaLength'),'header.schemaName');
 assert.equal(name,g.header.schema);
 assert.equal(name,r.schema);
 assert(/^SCH_\d+(?:_\d+)?_13006$/.test(name)&&!g.header.littleEndian);
 const baseFile=/^SCH_\d+_13006$/.test(name);
 assert.equal(baseFile,g.header.isBase);
 if(!baseFile)assert.equal(i16('header.maxNodeTypes'),g.header.maxTypes);
 assert(i32('header.userFieldSize')===0&&g.header.userfields===0);
 const base=X.bases,schemas=new Map();let editIndex=0;
 function descriptor(){
  const name=shortText('schema.fieldName');
  assert(/^[a-zA-Z_][a-zA-Z_0-9]*$/.test(name));
  let cl=i16('schema.pointerClass');
  if(cl===-32764)cl=null;
  const [n]=ptr('schema.fieldCount');
  const kind=cl?'p':shortText('schema.scalarKind');
  assert(/^[uclnwdpfivbh]$/.test(kind));
  let transmit=true;
  if(n===1){
   const flag=u8('schema.variableTransmitFlag');
   assert(flag===0||flag===1);
   transmit=flag===1;
  }
  bump(counts,'schemaDescriptors');
  return {name,kind,count:n===0?1:n===1?'*':n,ptrClass:cl,transmit};
 }
 function readSchema(type){
  const e=g.edits[editIndex++],a=p;
  assert(e&&e.type===type&&e.start===p);
  const declared=baseFile?255:u8('schema.declaredFieldCount');
  const standard=base[type];let fields=[],ops='';
  if(!standard){
   assert(!baseFile&&declared!==255);
   const className=shortText('schema.newClassName'),description=shortText('schema.newClassDescription');
   assert(/^[A-Z][A-Z_0-9]*$/.test(className)&&/^[\x20-\x7e]+$/.test(description));
   assert(className===e.name&&description===e.description);
   for(let i=0;i<declared;i++)fields.push(descriptor());
   ops='NEW';bump(counts,'newTypeDeclarations');
  }else if(declared===255){
   // The legacy base path is not used by these edited binary transmits.
   assert(!baseFile);
   fields=standard;
   bump(counts,'copyBaseSchemaSelectors');
  }else{
   let pos=0;
   while(true){
    const op=text(1,'schema.editOpcode');ops+=op;
    if(op==='Z')break;
    if(op==='C'||op==='D'){
     assert(pos<standard.length);
     if(op==='C')fields.push(standard[pos]);
     pos++;
    }else{
     assert(op==='I'||op==='A');
     fields.push(descriptor());
    }
   }
   assert(pos===standard.length&&fields.length===declared);
   bump(counts,'editedTypeDeclarations');
  }
  assert(p===e.end&&p>a&&declared===e.declared&&ops===e.ops);
  assert.deepEqual(fields,e.fields);
  schemas.set(type,fields);
  return fields;
 }
 const w={c:1,l:1,u:1,n:2,w:2,d:4,f:8,v:24,h:24,i:16,b:48};
 const ids=new Set();
 for(const [i,n] of g.nodes.entries()){
  assert(p===n.start);
  const tagAt=p,type=i16('node.type');
  assert(type===n.type&&type!==1);
  const schema=schemas.get(type)??readSchema(type);
  let amount=null,amountAt=null;
  if(schema.some(f=>f.count==='*')){
   amountAt=p;amount=i32('node.variableArrayLength');
   assert(amount>=0&&amount<=1000000);
   bump(counts,'variableCounts');
  }
  assert.equal(amount,n.length);
  const idAt=p,[id,iw]=ptr('node.signedIndex');
  assert(id>0&&!ids.has(id)&&id===n.index);
  ids.add(id);
  bump(counts,iw===2?'shortNodeIndices':'longNodeIndices');
  for(const f of schema){
   const count=f.count==='*'?amount:f.count;
   assert(Number.isSafeInteger(count)&&count>=0);
   if(f.count==='*'&&f.transmit===false){
    bump(counts,'untransmittedVariableFields');
    continue;
   }
   if(f.kind==='p'){
    // Only determine width. No payload pointer target is indexed here.
    for(let j=0;j<count;j++)ptr(null);
   }else{
    const width=w[f.kind];
    assert(width);
    bound(width*count);p+=width*count;
   }
   bump(counts,'payloadFieldsWidthOnly');
  }
  const next=g.nodes[i+1]?.start??b.length-4,nextTag=g.nodes[i+1]?.type??1;
  assert(p===n.end&&p===next&&p+2<=b.length&&b.readInt16BE(p)===nextTag);
  for(const shift of [-4,-2,2,4]){
   const s0=tagAt+shift,s1=idAt+shift,s2=amountAt===null?null:amountAt+shift,following=next+shift;
   bump(controls,'shiftedNodeWitnesses');
   if(s0<0||s0+2>b.length||following<0||following+2>b.length||s2!==null&&(s2<0||s2+4>b.length))continue;
   const q=pointerAt(s1);
   if(b.readInt16BE(s0)===type&&q?.[0]===id&&q[1]===iw&&
      (s2===null||b.readInt32BE(s2)===amount)&&b.readInt16BE(following)===nextTag)bump(controls,'shiftedNodeMatches');
  }
  bump(controls,'oppositeEndianNodeWitnesses');
  const alt=pointerAt(idAt,true);
  if(b.readInt16LE(tagAt)===type&&alt?.[0]===id&&alt[1]===iw&&
     (amountAt===null||b.readInt32LE(amountAt)===amount)&&b.readInt16LE(next)===nextTag)bump(controls,'oppositeEndianNodeMatches');
 }
 assert(editIndex===g.edits.length);
 const terminator=p,tagSpan=g.spans.at(-2),indexSpan=g.spans.at(-1);
 assert(tagSpan?.label==='node_type'&&tagSpan.value===1&&tagSpan.start===terminator&&tagSpan.end===terminator+2);
 assert(indexSpan?.label==='terminator_index'&&indexSpan.value===0&&indexSpan.start===terminator+2&&indexSpan.end===terminator+4);
 assert.equal(i16('end.nodeType'),1);
 const [last,lw]=ptr('end.nullIndex');
 assert(last===0&&lw===2&&p===terminator+4&&p===g.total&&p===g.consumed&&p===b.length);
 assert(marks.every((x,i)=>!i||marks[i-1][1]<=x[0]));
 const k=key(r.h,r.stream,r.frame),priorG=geometry.get(k),priorT=topology.get(k);
 assert(priorG&&priorT);
 geometry.delete(k);topology.delete(k);
 const overlays=[...priorG,...priorT].sort((a,b)=>a[0]-b[0]);
 let cur=0;
 for(const [a,z] of overlays){
  while(r.labels[cur][1]<=a)cur++;
  assert(r.labels[cur][0]<=a&&z<=r.labels[cur][1]&&r.labels[cur][2]==='plain');
 }
 assert(overlays.every((s,j)=>!j||overlays[j-1][1]<=s[0]));
 let pos=0,ol=0,bytes=0;
 const edits=[];
 for(const [a,z,label] of marks){
  while(r.labels[pos][1]<=a)pos++;
  const [lo,hi,old]=r.labels[pos];
  assert(lo<=a&&z<=hi&&old==='plain');
  while(ol<overlays.length&&overlays[ol][1]<=a)ol++;
  assert(!(overlays[ol]?.[0]<z));
  edits.push([a,z,label]);
  bytes+=z-a;
  bump(families,label,z-a);
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,edits]),assignmentDigest=sha(Buffer.from(row));
 if(ranges)console.log(row);
 const overlayBytes=overlays.reduce((s,x)=>s+x[1]-x[0],0);
 return {take:bytes,spans:edits.length,nodes:g.nodes.length,payloadBytesNotAssigned:r.bytes-bytes,overlayBytes,assignmentDigest};
}
let oleLib;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
  const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),ts=targets.get(h);
  if(!ts)continue;
  targets.delete(h);
  const o=M.isOLE2(raw)?O.read(raw):null,all=o?o.entries:M.readDirectory(raw);
  const ent=all.filter(e=>!o||e.type===2),cache=new Map();
  const archive=o?(oleLib??=library(R,S)).archive(raw):null;
  function read(e){
    if(o)return Buffer.from(o.stream(e));
    assert(e.size>=0&&e.size<=128*1024*1024);
    const b=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
    assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);
    return b;
  }
  const saves=H.saved(all.map(e=>e.name),n=>{
    assert(/(?:^|\/)History$/.test(n)); return read(ent.find(e=>e.name===n));
  });
  for(const t of ts){
    const e=ent[t.stream];
    assert.equal(t.container,o?'ole':'modern');
    assert.equal(t.code,saves.version??saves.history.at(-1)?.version);
    if(!cache.has(t.stream)){
      let name=e?.name;
      if(o){
        assert.equal(name,'LocalBodies');
        const names=archive.names.filter(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/.test(n));
        assert.equal(names.length,1);
        [name]=names;
      }
      const m=/^(?:Contents\/)?Config-(\d+)-FeatureBodies\/LocalBodies$/.exec(name);
      assert(m);
      const b=read(e);
      if(o)assert(b.equals(archive.read(name)));
      assert.equal(b.length,t.streamSize);
      cache.set(t.stream,{b,config:Number(m[1]),digest:sha(b)});
    }
    const {b,config,digest}=cache.get(t.stream);
    const xt=decode(b,t),g=X.parse(xt,true);
    const prior=t.labels.reduce((s,[a,z,kind])=>s+(kind==='plain'?z-a:0),0);
    const proof={h,code:t.code,config,stream:t.stream,frame:t.frame,offsets:[t.start,t.end],bytes:t.bytes,
                 chunks:t.chunks.length,streamDigest:digest,expandedDigest:sha(xt),priorPlain:prior};
    bump(counts,'verifiedFrames');bump(counts,'priorPlainBytes',prior);
    if(g.error||!g.terminated||g.consumed!==g.total){
      bump(counts,'parseRefusals');
      frames.push({...proof,refusal:'incompleteNativeTransmit',stop:g.consumed});
      continue;
    }
    assert(!g.header.littleEndian);
    const k=key(h,t.stream,t.frame),reference=priorProof.get(k),referenceTopo=topologyProof.get(k);
    assert(reference&&reference.streamDigest===proof.streamDigest&&reference.expandedDigest===proof.expandedDigest
           &&reference.code===proof.code&&reference.config===proof.config&&reference.bytes===proof.bytes);
    assert.deepEqual(reference.offsets,proof.offsets);
    assert(referenceTopo&&referenceTopo.expandedDigest===proof.expandedDigest&&referenceTopo.streamDigest===proof.streamDigest);
    assert.deepEqual(referenceTopo.offsets,proof.offsets);
    priorProof.delete(k);topologyProof.delete(k);
    const q=inspect(xt,g,t);
    bump(counts,'mappedSpans',q.spans);bump(counts,'mappedPlainBytes',q.take);
    bump(counts,'newSyntaxBytes',q.take);
    bump(counts,'priorOptionalBytes',q.overlayBytes);
    frames.push({...proof,...q,coarseAfterThreeIndexes:prior-q.overlayBytes-q.take});
  }
}
assert(!targets.size&&!priorProof.size&&!geometry.size&&!topologyProof.size&&!topology.size&&frames.length===289);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
for(const r of frames)if(r.assignmentDigest)rangeHash.update(r.assignmentDigest+'\n');
if(!ranges)console.log(JSON.stringify({counts,families,controls,
    orderedAssignmentDigest:rangeHash.digest('hex'),frames}));
