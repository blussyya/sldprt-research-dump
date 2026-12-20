'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===29);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],globalIds=new Map(),counts={
  absentSchema:0,declaredWithoutStoredWidth:0,unmatchedDeclaredWidth:0,literalNullSentinel:0,literalZero:0,literalNegative:0
};
const families={},coveredByPrior={},examples={},byVersion={};
const shifts={nodeWitnessTrials:0,nodeWitnessMatches:0,slotTrials:0,slotMatches:0,oppositeEndianTrials:0,oppositeEndianMatches:0};
function key(h,i,j){return h+':'+i+':'+j;}
function probe(proof,offsets,label){
 const prior=new Map(JSON.parse(fs.readFileSync(proof)).frames.map(x=>[key(x.h,x.stream,x.frame),x]));
 const fd=fs.openSync(offsets,'r'),buf=Buffer.alloc(128*1024);
 const index=new Map();
 let filePos=0,lineStart=0,carry=Buffer.alloc(0),header=null;
 while(true){
  const n=fs.readSync(fd,buf,0,buf.length,filePos);
  if(!n)break;
  let a=0;
  while(a<n){
   const nl=buf.indexOf(10,a),end=nl<0||nl>=n?n:nl;
   if(header===null){
    const b=Buffer.concat([carry,buf.subarray(a,Math.min(a+128,end))]);
    const m=/^\["([a-f0-9]{64})",(\d+),(\d+),/.exec(b.toString('ascii'));
    if(m)header=key(m[1],Number(m[2]),Number(m[3]));
    else{
     assert(end===n&&b.length<128);
     carry=b;
    }
   }
   if(end<n){
    assert(header&&prior.has(header)&&!index.has(header));
    index.set(header,[lineStart,filePos+end]);
    lineStart=filePos+end+1;header=null;carry=Buffer.alloc(0);
   }
   a=end+1;
  }
  filePos+=n;
 }
 assert(lineStart===filePos&&prior.size===289&&index.size===289);
 return {
  label, prior, index,
  read(h,i,j){
   const k=key(h,i,j),[a,z]=index.get(k),p=prior.get(k),data=Buffer.alloc(z-a);
   assert(fs.readSync(fd,data,0,data.length,a)===data.length&&sha(data)===p.assignmentDigest);
   const row=JSON.parse(data);
   assert(row[0]===h&&row[1]===i&&row[2]===j&&row[3].length===p.spans);
   assert(row[3].every((x,n)=>x[0]<x[1]&&(!n||row[3][n-1][1]<=x[0])));
   prior.delete(k);index.delete(k);
   return [p,row[3]];
  },
  finish(){assert(!prior.size&&!index.size);fs.closeSync(fd);}
 };
}
const refs=['geometry','topology','syntax','attribute','precision','carrier','genericAttribute'].map((name,i)=>probe(referenceArgs[2*i],referenceArgs[2*i+1],name));
refs.push(probe(referenceArgs[15],referenceArgs[16],'storedIds'),probe(referenceArgs[17],referenceArgs[18],'valueArrays'));
refs.push(probe(referenceArgs[19],referenceArgs[20],'extendedStoredIds'));
refs.push(probe(referenceArgs[21],referenceArgs[22],'definitionCodes'));
refs.push(probe(referenceArgs[23],referenceArgs[24],'loopFace'));
refs.push(probe(referenceArgs[25],referenceArgs[26],'attributeChains'));
refs.push(probe(referenceArgs[27],referenceArgs[28],'vertexShellHeads'));
const chart=new Map(JSON.parse(fs.readFileSync(referenceArgs[14])).frames.map(x=>[key(x.h,x.stream,x.frame),x]));
assert(chart.size===14);
for(const q of JSON.parse(fs.readFileSync(SC)))targets.set(q.h,[...(targets.get(q.h)??[]),q]);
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
const byNum=new Map(),byIdentifier=new Map();
const combos=new Map();
function record(map,k,v,frame,r){
 const o=map.get(k)??{uses:0,frames:new Set(),files:new Set(),codes:new Set(),alternatives:new Set(),byVersion:new Map()};
 o.uses++;o.frames.add(frame);o.files.add(r.h);o.codes.add(r.code);o.alternatives.add(v);
 const s=o.byVersion.get(r.code)??new Set();s.add(v);o.byVersion.set(r.code,s);map.set(k,o);
}
function inspect(b,g,r,frame){
 assert(g.header.schema===r.schema&&!g.header.littleEndian);
 const k=key(r.h,r.stream,r.frame),overlays=[];
 for(const ref of refs){
  const [old,ranges]=ref.read(r.h,r.stream,r.frame);
  assert(old.expandedDigest===frame.expandedDigest&&old.streamDigest===frame.streamDigest&&old.bytes===r.bytes&&old.code===r.code);
  assert.deepEqual(old.offsets,frame.offsets);
  assert(ranges.reduce((a,v)=>a+v[1]-v[0],0)===old.take);
  for(const [a,z] of ranges)overlays.push([a,z,ref.label]);
 }
 const ch=chart.get(k);chart.delete(k);
 if(ch){
  assert(ch.expandedDigest===frame.expandedDigest&&ch.streamDigest===frame.streamDigest&&ch.bytes===r.bytes);
  for(const [a,z] of ch.candidateSpans)overlays.push([a,z,'chart']);
 }
 overlays.sort((a,b)=>a[0]-b[0]);
 assert(overlays.every(([a,z],i)=>a>=0&&a<z&&z<=r.bytes&&(!i||overlays[i-1][1]<=a)));
 let pos=0;
 for(const [a,z] of overlays){
  while(r.labels[pos][1]<=a)pos++;
  assert(r.labels[pos][0]<=a&&z<=r.labels[pos][1]&&r.labels[pos][2]==='plain');
 }
 const P=new Map(g.nodes.map(n=>[n.index,n])),fields=new Map(),is=g.spans.filter(s=>s.label==='node_index'),shape=new Map(g.edits.map(e=>[e.type,e.fields]));
 const idx=new Map(g.nodes.map((n,i)=>[n.index,is[i]]));
 assert(is.length===g.nodes.length);
 for(const s of g.spans){
  if(!s.node)continue;
  const n=P.get(s.node),f=s.label.slice(n.name.length+1);
  if(!(n.type===79&&f==='string'||n.type===80||n.type===81&&f==='definition'))continue;
  const row=fields.get(n.index)??new Map();assert(!row.has(f));row.set(f,s);fields.set(n.index,row);
 }
 const field=(n,f)=>n&&fields.get(n.index)?.get(f);
 function ptr(p,le=false){
  if(p<0||p+2>b.length)return null;
  const q=le?b.readInt16LE(p):b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=le?b.readInt16LE(p+2):b.readInt16BE(p+2);return hi>0?[hi*32767-q-1,4]:null;
 }
 const checked=new Set();
 function node(n){
  if(checked.has(n.index))return;
  const a=idx.get(n.index),q=ptr(a.start);
  assert(q&&q[0]===n.index&&q[1]===a.end-a.start&&a.value===n.index&&b.readInt16BE(n.start)===n.type);
  checked.add(n.index);
 }
 function word(n,f){
  const s=field(n,f);if(!s)return null;
  const q=ptr(s.start),a=idx.get(n.index);
  assert(q&&q[0]===s.value&&s.value===n.values[f]&&s.start+q[1]===s.end&&s.kind==='p'&&s.start>=a.end&&s.end<=n.end);
  assert(shape.get(n.type).some(x=>x.name===f&&x.kind==='p'&&x.count===1));
  if(!q[0])assert(q[1]===2&&b.readInt16BE(s.start)===1);
  node(n);return {s,id:q[0],width:q[1]};
 }
 const defs=new Map(),rawNums=new Map(),rawNames=new Map(),local={},candidate=[];
 for(const n of g.nodes){
  if(n.type!==80)continue;
  bump(counts,'definitionNodes');
  const a=idx.get(n.index),m=fields.get(n.index),layout=shape.get(80);
  assert(n.length===b.readInt32BE(a.start-4));
  let end=a.end;
  for(const [f,s] of m){
   const d=layout.find(x=>x.name===f);assert(d&&d.kind===s.kind&&s.start===end);end=s.end;
  }
  assert(end===n.end&&m.size===layout.length);
  const x=P.get(word(n,'identifier')?.id),s=field(n,'type_id'),declared=layout.find(x=>x.name==='type_id');
  if(!s||!declared){bump(counts,'definitionTypeIdAbsent');continue;}
  if(x?.type!==79){bump(counts,'unboundDefinitionIdentifier');continue;}
  node(x);
  const id=field(x,'string');
  assert(id&&id.kind==='c'&&id.start===idx.get(x.index).end&&id.end===x.end&&id.end-id.start===x.length);
  const raw=b.subarray(id.start,id.end);
  assert(raw.equals(Buffer.from(id.value,'latin1'))&&s.kind==='d'&&declared.kind==='d'&&declared.count===1&&s.end-s.start===4);
  const num=b.readInt32BE(s.start),kind=num===-32764?'literalNullSentinel':num===0?'literalZero':num<0?'literalNegative':'literalPositive';
  assert((num===-32764?null:num)===s.value&&s.value===n.values.type_id);
  bump(counts,kind);bump(local,kind);
  const name=sha(raw),codes=field(n,'fields'),mask=field(n,'legal_owners');
  assert(codes?.kind==='u'&&codes.end-codes.start===n.length&&mask?.kind==='l');
  const form=JSON.stringify([n.length,codes.value,mask.end-mask.start]);
  const v=defs.get(n.index)??{members:0,s,num,kind};
  defs.set(n.index,v);
  bump(counts,num===n.index?'sameAsOwnTransportIndex':P.get(num)?.type===80?'sameAsOtherLocalDefinitionIndex':P.has(num)?'sameAsOtherLocalNodeIndex':'doesNotNameAnyLocalNodeIndex');
  if(num===x.index)bump(counts,'sameAsIdentifierTransportIndex');
  if(num!==-32764){
   record(byNum,num,name,k,r);record(byIdentifier,name,num,k,r);
   record(combos,JSON.stringify([name,num]),form,k,r);
   const ns=rawNums.get(num)??new Set();ns.add(name);rawNums.set(num,ns);
   const ids=rawNames.get(name)??new Set();ids.add(num);rawNames.set(name,ids);
  }
  for(const d of [-4,-2,2,4]){
   const q=ptr(a.start+d);
   bump(shifts,'jointTrials');
   if(n.start+d>=0&&n.start+d+2<=b.length&&s.start+d>=0&&s.end+d<=b.length&&b.readInt16BE(n.start+d)===n.type&&q?.[0]===n.index&&b.readInt32BE(s.start+d)===num)bump(shifts,'jointMatches');
   if(s.start+d>=a.end&&s.end+d<=n.end){
    bump(shifts,'singleSlotTrials');if(b.readInt32BE(s.start+d)===num)bump(shifts,'singleSlotTies');
   }
  }
  bump(shifts,'oppositeEndianTrials');if(b.readInt32LE(s.start)===num)bump(shifts,'oppositeEndianTies');
 }
 for(const n of g.nodes){
  if(n.type!==81)continue;
  const own=word(n,'definition'),d=defs.get(own?.id);
  if(!d){bump(counts,'attributeWithoutTypedDefinition');continue;}
  d.members++;bump(counts,'attributeBinding');
  if(d.num===own.id)bump(counts,'bindingNumericCoincidenceOwnDefinition');
  else if(P.get(d.num)?.type===80)bump(counts,'bindingNumericCoincidenceOtherDefinition');
 }
 for(const {s,kind,members} of defs.values()){
  if(!members)bump(counts,'unusedTypedDefinitions');
  else bump(counts,'usedTypedDefinitions');
  candidate.push([s.start,s.end,'localAttributeTypeId.ATTRIB_DEF.type_id.'+kind]);
 }
 for(const q of rawNums.values())if(q.size>1)bump(counts,'differentIdentifierSameNumberInFrame');
 for(const q of rawNames.values())if(q.size>1)bump(counts,'differentNumberSameIdentifierInFrame');
 const out=[];let pi=0,ov=0,bytes=0,oldBytes=0;
 for(const [a,z,label] of candidate){
  while(r.labels[pi][1]<=a)pi++;
  const [lo,hi,known]=r.labels[pi];assert(lo<=a&&z<=hi);
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  if(known!=='plain'||overlays[ov]?.[0]<z){
   if(known==='plain')assert(overlays[ov][0]<=a&&z<=overlays[ov][1]);
   oldBytes+=z-a;continue;
  }
  bytes+=z-a;out.push([a,z,label]);
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,out]);
 assert(out.every(([a,z],i)=>a<z&&(!i||out[i-1][1]<=a)));
 if(streamRanges)console.log(row);
 return {verifiedSpans:candidate.length,take:bytes,spans:out.length,oldBytes,assignmentDigest:sha(Buffer.from(row)),
          overlayBytes:overlays.reduce((n,s)=>n+s[1]-s[0],0),local};
}
function summarize(map){
 const t={distinct:map.size,reusedFrames:0,reusedFiles:0,reusedCodes:0,multipleAlternatives:0,multipleAlternativesSameCode:0,multipleAlternativesAcrossCodes:0};
 for(const o of map.values()){
  if(o.frames.size>1)t.reusedFrames++;
  if(o.files.size>1)t.reusedFiles++;
  if(o.codes.size>1)t.reusedCodes++;
  if(o.alternatives.size>1){
   t.multipleAlternatives++;
   const same=[...o.byVersion.values()].some(s=>s.size>1);
   if(same)t.multipleAlternativesSameCode++;
   if(o.codes.size>1)t.multipleAlternativesAcrossCodes++;
  }
 }
 return t;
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
    const census=inspect(xt,g,t,proof);
    bump(counts,'verifiedSpans',census.verifiedSpans);
    bump(counts,'newBytes',census.take);
    bump(counts,'newSpans',census.spans);
    bump(counts,'preservedEarlierBytes',census.oldBytes);
    frames.push({...proof,...census});

  }
}
assert(targets.size===0&&frames.length===289&&chart.size===0);
for(const ref of refs)ref.finish();
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
const index=createHash('sha256');
for(const f of frames)index.update(f.assignmentDigest+'\n');
const prior=frames.reduce((s,r)=>s+r.priorPlain-r.overlayBytes,0);
assert(prior===1865056);
if(!streamRanges)console.log(JSON.stringify({counts,shifts,numberToIdentifier:summarize(byNum),identifierToNumber:summarize(byIdentifier),identifierNumberToDeclaredShape:summarize(combos),earlierResidual:prior,
    coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
