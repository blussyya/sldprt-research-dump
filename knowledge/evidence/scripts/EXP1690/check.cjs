'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===8);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],counts={absentSchema:0,declaredButNotTransmitted:0,unmatchedSlotWidth:0,
  literalNull:0,positiveZero:0,negativeZero:0,finitePositive:0,finiteNegative:0,nonfinite:0};
const families={},exceptions={},relations={},positiveExtrema={};
const sentinel=Buffer.alloc(8);
sentinel.writeDoubleBE(-3.14158e13);
const wordsByRole={},priorByLabel={},controls={
  shiftedNonzeroReads:0,shiftedNonzeroMatches:0,shiftedSentinelReads:0,shiftedSentinelMatches:0,
  oppositeEndianReads:0,oppositeEndianMatches:0
};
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
const refs=['geometry','topology','syntax','attribute'].map((name,i)=>probe(referenceArgs[2*i],referenceArgs[2*i+1],name));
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
const fields={12:['res_linear','res_size'],14:['tolerance'],16:['tolerance'],18:['tolerance']};
const classes={12:'BODY',14:'FACE',16:'EDGE',18:'VERTEX'};
function inspect(b,g,r,frame){
 assert(g.header.schema===r.schema&&!g.header.littleEndian);
 const overlays=[],frameCoverage={};
 for(const ref of refs){
  const [old,offsets]=ref.read(r.h,r.stream,r.frame);
  assert(old.expandedDigest===frame.expandedDigest&&old.streamDigest===frame.streamDigest&&old.bytes===r.bytes&&old.code===r.code);
  assert.deepEqual(old.offsets,frame.offsets);
  const width=offsets.reduce((a,v)=>a+v[1]-v[0],0);
  assert.equal(width,old.take);
  frameCoverage[ref.label]=width;
  for(const [a,z] of offsets)overlays.push([a,z,ref.label]);
 }
 overlays.sort((a,b)=>a[0]-b[0]);
 assert(overlays.every(([a,z],i)=>a>=0&&a<z&&z<=r.bytes&&(!i||overlays[i-1][1]<=a)));
 let p0=0;
 for(const [a,z] of overlays){
  while(r.labels[p0][1]<=a)p0++;
  assert(r.labels[p0][0]<=a&&z<=r.labels[p0][1]&&r.labels[p0][2]==='plain');
 }
 const N=new Map(g.nodes.filter(n=>Object.hasOwn(fields,n.type)).map(n=>[n.index,n]));
 const spans=new Map(),schemas=new Map(g.edits.map(e=>[e.type,e.fields]));
 for(const s of g.spans){
  const n=N.get(s.node);
  if(!n)continue;
  const name=s.label.slice(n.name.length+1);
  if(n.name+'.'+name!==s.label||!fields[n.type].includes(name))continue;
  const k=n.index+'.'+name;
  assert(!spans.has(k));spans.set(k,s);
 }
 const found=[],local={},frameExceptions={};
 function exception(role,state,n,at,word){
  const k=role+'.'+state, ex=exceptions[k]??{count:0,byCode:{},examples:[]};
  exceptions[k]=ex;
  ex.count++;bump(ex.byCode,r.code);bump(frameExceptions,k);
  if(ex.examples.length<12)ex.examples.push([r.h,r.stream,r.frame,n.index,at,word]);
 }
 const linearByBody=new Map(),sizeByBody=new Map(),positiveLocal=[];
 for(const n of N.values()){
  assert(n.name===classes[n.type]&&b.readInt16BE(n.start)===n.type);
  const schema=schemas.get(n.type);
  assert(schema);
  for(const name of fields[n.type]){
   const role=n.name+'.'+name,k=n.index+'.'+name,s=spans.get(k),definition=schema.find(f=>f.name===name);
   const report=families[role]??{status:{},byCode:{},retainedBytes:0,newBytes:0};
   families[role]=report;
   const byCode=report.byCode[r.code]??={};
   bump(counts,'candidateSlots');
   const record=state=>{bump(report.status,state);bump(byCode,state);bump(counts,state);bump(local,role+'.'+state);};
   if(!definition){
    assert(!s&&!Object.hasOwn(n.values,name));
    record('absentSchema');exception(role,'absentSchema',n,null,null);continue;
   }
   assert(s);
   if(s.start===s.end){
    record('declaredButNotTransmitted');exception(role,'declaredButNotTransmitted',n,s.start,null);continue;
   }
   if(definition.kind!=='f'||s.kind!=='f'||definition.count!==1||s.end-s.start!==8){
    record('unmatchedSlotWidth');exception(role,'unmatchedSlotWidth',n,s.start,null);continue;
   }
   assert(s.start>=n.start&&s.end<=n.end&&s.end<=b.length);
   const word=b.subarray(s.start,s.end),hex=word.toString('hex'),raw=b.readDoubleBE(s.start);
   if(word.equals(sentinel))assert(s.value===null&&n.values[name]===null);
   else assert(Object.is(raw,s.value)&&Object.is(raw,n.values[name]));
   const state=word.equals(sentinel)?'literalNull':!Number.isFinite(raw)?'nonfinite':
               Object.is(raw,-0)?'negativeZero':raw===0?'positiveZero':raw>0?'finitePositive':'finiteNegative';
   record(state);
   const freq=wordsByRole[role]??={};bump(freq,hex);
   if(!['literalNull','finitePositive'].includes(state))exception(role,state,n,s.start,hex);
   if(state==='finitePositive'){
    const loc=[hex,r.h,r.stream,r.frame,n.index,s.start,s.end],range=positiveExtrema[role]??={};
    if(!range.first||hex<range.first[0])range.first=loc;
    if(!range.last||hex>range.last[0])range.last=loc;
   }
   if(state==='finitePositive'&&n.type===12){
    (name==='res_linear'?linearByBody:sizeByBody).set(n.index,hex);
   }else if(state==='finitePositive'){
    positiveLocal.push({n,role,raw,hex});
   }
   if(state!=='nonfinite'){
    const round=Buffer.alloc(8);
    round.writeDoubleBE(raw);
    assert(round.equals(word));
    found.push([s.start,s.end,'localPrecision.'+role+'.'+state,role]);
   }
   if(state==='literalNull'||state==='finitePositive'||state==='finiteNegative'){
    const sentinel=state==='literalNull';
    for(const shift of [-4,-2,2,4]){
     const p=s.start+shift;
     if(p<n.start||p+8>n.end)continue;
     bump(controls,sentinel?'shiftedSentinelReads':'shiftedNonzeroReads');
     if(b.subarray(p,p+8).equals(word))bump(controls,sentinel?'shiftedSentinelMatches':'shiftedNonzeroMatches');
    }
    bump(controls,'oppositeEndianReads');
    if(Object.is(b.readDoubleLE(s.start),raw))bump(controls,'oppositeEndianMatches');
   }
  }
 }
 // Compare stored positive words only inside this same complete single-BODY transmit.
 // This is not an active selection or a numerical tolerance test.
 const bodies=[...N.values()].filter(n=>n.type===12);
 if(bodies.length===1){
  const id=bodies[0].index,linear=linearByBody.get(id),size=sizeByBody.get(id);
  if(linear&&size)bump(relations,linear===size?'bodyLinearEqualsSizeBits':'bodyLinearDiffersFromSizeBits');
  for(const x of positiveLocal){
   if(!linear){bump(relations,x.role+'.noPositiveBodyLinearWord');continue;}
   const bodyLinearValue=Buffer.from(linear,'hex').readDoubleBE();
   bump(relations,x.role+(x.raw<bodyLinearValue?'.lessThanBodyLinear':x.raw>bodyLinearValue?'.greaterThanBodyLinear':'.equalBodyLinear'));
  }
 }else bump(relations,'framesWithoutSingleBodyGrouping');
 found.sort((a,b)=>a[0]-b[0]);
 assert(found.every((s,i)=>!i||found[i-1][1]<=s[0]));
 const edits=[];let cur=0,ov=0,bytes=0,staticBytes=0;
 for(const [a,z,label,role] of found){
  while(r.labels[cur][1]<=a)cur++;
  const [lo,hi,before]=r.labels[cur];
  assert(lo<=a&&z<=hi);
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  assert(!(overlays[ov]?.[0]<z));
  if(before!=='plain'){
   bump(priorByLabel,before,z-a);staticBytes+=z-a;families[role].retainedBytes+=z-a;
   continue;
  }
  edits.push([a,z,label]);bytes+=z-a;families[role].newBytes+=z-a;
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,edits]);
 if(streamRanges)console.log(row);
 const assignmentDigest=sha(Buffer.from(row));
 return {frameCoverage,verifiedWords:found.length,spans:edits.length,take:bytes,staticBytes,
         assignmentDigest,frameExceptions,fieldStates:local};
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
    bump(counts,'verifiedWords',census.verifiedWords);bump(counts,'mappedSpans',census.spans);
    bump(counts,'newPrecisionBytes',census.take);bump(counts,'preservedPrecisionBytes',census.staticBytes);
    frames.push({...proof,...census});
  }
}
assert(targets.size===0&&frames.length===289);
for(const ref of refs)ref.finish();
assert(counts.verifiedWords*8===counts.newPrecisionBytes+counts.preservedPrecisionBytes);
assert(counts.preservedPrecisionBytes===3960);
const before=6667955;
for(const f of frames)bump(counts,'earlierOptionalBytes',Object.values(f.frameCoverage).reduce((a,b)=>a+b,0));
assert(counts.priorPlainBytes-counts.earlierOptionalBytes===before);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
const index=createHash('sha256');
for(const f of frames)index.update(f.assignmentDigest+'\n');
if(!streamRanges)console.log(JSON.stringify({counts,families,priorByLabel,controls,wordsByRole,positiveExtrema,relations,exceptions,
  coarseBefore:before,coarseAfter:before-counts.newPrecisionBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
