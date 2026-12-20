'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===19);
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
const EXCLUDED=new Set([13,14,16,18,19,29,81]);
const oldNames=new Set([...EXCLUDED].map(t=>X.names[t]));
const declaredInBase=new Set(Object.entries(X.bases).filter(([,f])=>f.some(x=>x.name==='node_id')).map(([k])=>Number(k)));
const SENTINEL=-32764;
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
 const chartRow=chart.get(k);chart.delete(k);
 if(chartRow){
  assert(chartRow.expandedDigest===frame.expandedDigest&&chartRow.streamDigest===frame.streamDigest&&chartRow.bytes===r.bytes);
  for(const [a,z] of chartRow.candidateSpans)overlays.push([a,z,'chart']);
 }
 overlays.sort((a,b)=>a[0]-b[0]);
 assert(overlays.every(([a,z],i)=>a>=0&&a<z&&z<=r.bytes&&(!i||overlays[i-1][1]<=a)));
 let pos=0;
 for(const [a,z] of overlays){
  while(r.labels[pos][1]<=a)pos++;
  assert(r.labels[pos][0]<=a&&z<=r.labels[pos][1]&&r.labels[pos][2]==='plain');
 }
 const indexSpans=g.spans.filter(x=>x.label==='node_index');
 assert(indexSpans.length===g.nodes.length);
 const schema=new Map(g.edits.map(e=>[e.type,e.fields]));
 const relevant=new Map(g.nodes.flatMap((n,i)=>!EXCLUDED.has(n.type)&&n.name&&
   (declaredInBase.has(n.type)||schema.get(n.type)?.some(f=>f.name==='node_id'))?[[n.index,{n,i}]]:[]));
 const rawSlots=new Map();
 const spanBounds=new Map();
 for(const [j,span] of g.spans.entries()){
  if(span.node&&!spanBounds.has(span.node))spanBounds.set(span.node,j);
  const o=relevant.get(span.node);
  if(!o||span.label!==o.n.name+'.node_id')continue;
  assert(!rawSlots.has(span.node));
  rawSlots.set(span.node,span);
 }
 const ptrAt=(q,le=false)=>{
  if(q<0||q+2>b.length)return null;
  const a=le?b.readInt16LE(q):b.readInt16BE(q);
  if(a>0)return [a-1,2];
  if(!a||q+4>b.length)return null;
  const hi=le?b.readInt16LE(q+2):b.readInt16BE(q+2);
  return hi>0?[hi*32767-a-1,4]:null;
 };
 const local={},seenPointers=new Set(),positive=new Map(),byType=new Map(),candidate=[];
 const v0=byVersion[r.code]??={frames:0,slots:{},duplicates:{}};
 v0.frames++;
 function sample(name,n,s,v){
  const a=examples[name]??=[];
  if(a.length<6)a.push([r.h,r.stream,r.frame,n.name,s?.start??null,s?.end??null]);
 }
 for(const {n,i} of relevant.values()){
  assert(n.name===X.names[n.type]&&b.readInt16BE(n.start)===n.type);
  const at=indexSpans[i],w=ptrAt(at.start);
  assert(w&&w[0]===n.index&&w[1]===at.end-at.start&&at.value===n.index&&at.start>=n.start+2&&at.end<=n.end);
  assert(n.index>0&&!seenPointers.has(n.index));seenPointers.add(n.index);
  bump(counts,w[1]===2?'transportShortIndex':'transportLongIndex');
  bump(counts,'candidateNodes');
  const def=schema.get(n.type)?.find(f=>f.name==='node_id'),s=rawSlots.get(n.index);
  const type=n.name,m=families[type]??={slots:{},coarseBytes:0,retainedBytes:0};
  function state(k){bump(m.slots,k);bump(local,type+'.'+k);bump(counts,k);bump(v0.slots,type+'.'+k);}
  if(!def){
   assert(!s&&!Object.hasOwn(n.values,'node_id'));
   state('absentSchema');sample(type+'.absent',n,null,null);continue;
  }
  if(!s||s.start===s.end){
   state('declaredWithoutStoredWidth');sample(type+'.noStoredWidth',n,s,null);continue;
  }
  if(def.kind!=='d'||s.kind!=='d'||def.count!==1||s.end-s.start!==4){
   state('unmatchedDeclaredWidth'); sample(type+'.unmatchedWidth',n,s,null);continue;
  }
  assert(s.start>=at.end&&s.end<=n.end);
  const ordered=g.spans.slice(spanBounds.get(n.index),spanBounds.get(n.index)+schema.get(n.type).length);
  assert(ordered.length===schema.get(n.type).length&&ordered[0].start===at.end&&ordered.at(-1).end===n.end&&ordered.includes(s));
  for(const [j,slot] of ordered.entries()){
   const field=schema.get(n.type)[j];
   assert(slot.node===n.index&&slot.label===n.name+'.'+field.name&&slot.kind===field.kind);
   if(j)assert(ordered[j-1].end===slot.start);
  }
  const v=b.readInt32BE(s.start);
  assert(s.value===(v===SENTINEL?null:v)&&s.value===n.values.node_id);
  const out=Buffer.alloc(4);out.writeInt32BE(v);
  assert(out.equals(b.subarray(s.start,s.end)));
  const kind=v===SENTINEL?'literalNullSentinel':v===0?'literalZero':v<0?'literalNegative':'literalPositive';
  state(kind);
  bump(counts,'checkedStoredIdSlots');
  if(kind!=='literalPositive')sample(type+'.'+kind,n,s,v);
  if(v===n.index){
   sample('numericEqualityOnly',n,s,v);
   bump(counts,'storedEqualsTransportNumeric');
   bump(m.slots,'storedEqualsTransportNumeric');bump(v0.slots,type+'.storedEqualsTransportNumeric');
  }
  if(v>0){
   const a=positive.get(v)??[];a.push(n);positive.set(v,a);
   const tk=type+':'+v,b=byType.get(tk)??[];b.push(n);byType.set(tk,b);
  }
  for(const sh of [-4,-2,2,4]){
   const tagAt=n.start+sh,idxAt=at.start+sh,slotAt=s.start+sh;
   if(slotAt>=at.end&&slotAt+4<=n.end){
    bump(shifts,'slotTrials');if(b.readInt32BE(slotAt)===v)bump(shifts,'slotMatches');
   }
   bump(shifts,'nodeWitnessTrials');
   if(tagAt<0||tagAt+2>b.length||slotAt<0||slotAt+4>b.length)continue;
   const other=ptrAt(idxAt);
   if(b.readInt16BE(tagAt)===n.type&&other?.[0]===n.index&&other[1]===w[1]&&b.readInt32BE(slotAt)===v)
    bump(shifts,'nodeWitnessMatches');
  }
  bump(shifts,'oppositeEndianTrials');
  const rev=ptrAt(at.start,true);
  if(b.readInt16LE(n.start)===n.type&&rev?.[0]===n.index&&rev[1]===w[1]&&b.readInt32LE(s.start)===v)
   bump(shifts,'oppositeEndianMatches');
  candidate.push([s.start,s.end,'localStoredId.'+type+'.node_id.'+kind,type]);
 }
 const duplicates={groups:0,uses:0,extra:0,crossTypeGroups:0,withinTypeGroups:0,withinTypeUses:0,
                   sharedWithPreviousScope:0,newUsesSharedWithPreviousScope:0};
 const oldNumbers=new Set();
 for(const span of g.spans){
  if(!span.node||!span.label.endsWith('.node_id')||!oldNames.has(span.label.slice(0,-8)))continue;
  assert(span.kind==='d'&&span.end-span.start===4);
  const raw=b.readInt32BE(span.start);
  assert(raw>0&&raw===span.value);
  oldNumbers.add(raw);
 }
 for(const [id,list] of positive){
  if(!oldNumbers.has(id))continue;
  duplicates.sharedWithPreviousScope++;duplicates.newUsesSharedWithPreviousScope+=list.length;
 }
 for(const [v,rows] of positive){
  const row=rows[0],slot=rawSlots.get(row.index);
  const loc=[r.h,r.stream,r.frame,row.name,slot.start,slot.end];
  const occurrence=globalIds.get(v)??{frames:0,uses:0,first:loc};
  occurrence.frames++;occurrence.uses+=rows.length;
  if(!occurrence.crossPart&&occurrence.first[0]!==r.h)occurrence.crossPart=loc;
  globalIds.set(v,occurrence);
  if(rows.length<2)continue;
  duplicates.groups++;duplicates.uses+=rows.length;duplicates.extra+=rows.length-1;
  if(new Set(rows.map(a=>a.type)).size>1)duplicates.crossTypeGroups++;
  sample('storedPositiveCollision',rows[0],rawSlots.get(rows[0].index),v);
 }
 for(const list of byType.values())if(list.length>1){duplicates.withinTypeGroups++;duplicates.withinTypeUses+=list.length;}
 for(const [k,n] of Object.entries(duplicates)){bump(v0.duplicates,k,n);bump(counts,'duplicate.'+k,n);}
 candidate.sort((a,b)=>a[0]-b[0]);
 assert(candidate.every(([a,z],i)=>a<z&&(!i||candidate[i-1][1]<=a)));
 const out=[];let pi=0,ov=0,bytes=0,oldBytes=0;
 for(const [a,z,label,type] of candidate){
  while(r.labels[pi][1]<=a)pi++;
  const [lo,hi,old]=r.labels[pi];
  assert(lo<=a&&z<=hi);
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  if(old!=='plain'||overlays[ov]?.[0]<z){
   if(old==='plain')assert(overlays[ov][0]<=a&&z<=overlays[ov][1]);
   bump(coveredByPrior,old==='plain'?overlays[ov][2]:old,z-a);
   oldBytes+=z-a;families[type].retainedBytes+=z-a;continue;
  }
  out.push([a,z,label]);bytes+=z-a;families[type].coarseBytes+=z-a;
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,out]);
 if(streamRanges)console.log(row);
 return {verifiedSpans:candidate.length,take:bytes,spans:out.length,oldBytes,assignmentDigest:sha(Buffer.from(row)),
          overlayBytes:overlays.reduce((n,s)=>n+s[1]-s[0],0),local,duplicates};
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
assert(prior===2654960);
const repeating={distinct:globalIds.size,multipleFrames:0,multipleFiles:0,usesInRepeatedFrameNumbers:0,samples:[]};
for(const [id,r] of globalIds){
 if(r.frames>1){
  repeating.multipleFrames++;repeating.usesInRepeatedFrameNumbers+=r.uses;
 }
 if(r.crossPart){
  repeating.multipleFiles++;
  if(repeating.samples.length<6)repeating.samples.push([r.first,r.crossPart]);
 }
}
if(!streamRanges)console.log(JSON.stringify({counts,families,coveredByPrior,shifts,examples,byVersion,crossFrameLiteralNumbers:repeating,
    earlierResidual:prior,coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
