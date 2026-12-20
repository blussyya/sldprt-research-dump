'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===21);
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
const ownerEvidence=new Map(),variants={},actions={};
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
 const schema=new Map(g.edits.map(e=>[e.type,e.fields])),slots=new Map(),byId=new Map(g.nodes.map(n=>[n.index,n]));
 const indexSpans=g.spans.filter(s=>s.label==='node_index');
 assert(indexSpans.length===g.nodes.length);
 const idx=new Map(g.nodes.map((n,i)=>[n.index,indexSpans[i]]));
 for(const s of g.spans){
  if(!s.node)continue;
  const n=byId.get(s.node);
  if(n.type!==80&&!(n.type===81&&['ATTRIBUTE.owner','ATTRIBUTE.definition'].includes(s.label)))continue;
  const ss=slots.get(n.index)??[];ss.push(s);slots.set(n.index,ss);
 }
 const ptr=(p)=>{
  if(p<0||p+2>b.length)return null;
  const q=b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=b.readInt16BE(p+2);return hi>0?[hi*32767-q-1,4]:null;
 };
 const confirm=n=>{
  const a=idx.get(n.index),w=ptr(a.start);
  assert(b.readInt16BE(n.start)===n.type&&w&&w[0]===n.index&&w[1]===a.end-a.start&&a.value===n.index);
  return a;
 };
 const mask=new Map(),local={},candidate=[],unique=new Set(),defFields=schema.get(80);
 for(const n of g.nodes){
  if(n.type!==80)continue;
  const a=confirm(n),ss=slots.get(n.index);
  assert(ss.length===defFields.length&&ss[0].start===a.end&&ss.at(-1).end===n.end);
  assert(n.length===b.readInt32BE(a.start-4));
  for(const [j,s] of ss.entries()){
   const f=defFields[j];
   assert(s.label==='ATTRIB_DEF.'+f.name&&s.kind===f.kind&&(!j||ss[j-1].end===s.start));
  }
  for(const [name,kind] of [['actions','u'],['legal_owners','l']]){
   const j=defFields.findIndex(f=>f.name===name);
   if(j<0){bump(counts,name+'.absentSchema');continue;}
   const f=defFields[j],s=ss[j],nUnits=f.count==='*'?n.length:f.count;
   assert(f.kind===kind&&s.end-s.start===nUnits&&Array.isArray(s.value)&&s.value.length===nUnits);
   const raw=b.subarray(s.start,s.end);
   bump(counts,name+'.nodes');bump(counts,name+'.bytes',nUnits);bump(variants,r.code+':'+name+':'+nUnits);
   for(const [i,x] of raw.entries()){
    assert(kind==='l'?(x===0||x===1)&&s.value[i]===Boolean(x):s.value[i]===x);
    if(kind==='l')bump(counts,x?'ownerTrue':'ownerFalse');
    else{
     const set=actions[i]??new Set();set.add(x);actions[i]=set;
     if(!x)bump(counts,'actionZero');
    }
   }
   if(kind==='l')mask.set(n.index,raw);
   for(const d of [-4,-2,2,4]){
    if(s.start+d>=a.end&&s.end+d<=n.end){
     bump(shifts,name+'.slotTrials');
     if(b.subarray(s.start+d,s.end+d).equals(raw))bump(shifts,name+'.slotTies');
    }
    bump(shifts,name+'.wholeTrials');
    const w=ptr(a.start+d);
    if(n.start+d>=0&&n.start+d+2<=b.length&&b.readInt16BE(n.start+d)===n.type&&w?.[0]===n.index&&
       b.subarray(s.start+d,s.end+d).equals(raw))bump(shifts,name+'.wholeMatches');
   }
   candidate.push([s.start,s.end,'localAttributeDef.'+name+(kind==='l'?'.literalBoolOctets':'.declaredCodeOctets'),name]);
  }
 }
 for(const n of g.nodes){
  if(n.type!==81)continue;
  confirm(n);
  const ss=slots.get(n.index),target={};
  for(const name of ['definition','owner']){
   const s=ss.find(x=>x.label==='ATTRIBUTE.'+name),w=ptr(s.start);
   assert(w&&w[0]===n.values[name]&&w[1]===s.end-s.start);
   target[name]=byId.get(w[0]);
  }
  const d=target.definition,o=target.owner;
  if(d?.type!==80||!mask.has(d.index)){bump(counts,'attributeMissingTypedDefinitionMask');continue;}
  if(!o){bump(counts,'attributeMissingLocalOwner');continue;}
  confirm(d);confirm(o);
  const raw=mask.get(d.index),name=o.name??'unnamedNativeType',m=ownerEvidence.get(name)??new Map();
  const f=m.get(r.h)??{counts:Array.from(raw,()=>0),observations:0,singleTrue:0,allTrue:0,allFalse:0,definitionObservations:0,definitionCounts:Array.from(raw,()=>0)};
  assert(f.counts.length===raw.length);
  for(let i=0;i<raw.length;i++)f.counts[i]+=raw[i];
  const sum=raw.reduce((a,v)=>a+v,0);
  if(sum===1)f.singleTrue++;
  if(sum===raw.length)f.allTrue++;
  if(!sum)f.allFalse++;
  const pair=d.index+':'+o.type;
  if(!unique.has(pair)){
   unique.add(pair);f.definitionObservations++;
   for(let i=0;i<raw.length;i++)f.definitionCounts[i]+=raw[i];
  }
  f.observations++;m.set(r.h,f);ownerEvidence.set(name,m);
  bump(counts,'typedAttributeOwnerMaskJoins');bump(local,name);
 }
 const out=[];let pi=0,ov=0,bytes=0,oldBytes=0;
 for(const [a,z,label,name] of candidate){
  while(r.labels[pi][1]<=a)pi++;
  const cut=[a,z];
  for(let p=pi;r.labels[p]&&r.labels[p][0]<z;p++){
   const [lo,hi,k]=r.labels[p];
   if(k!=='plain')cut.push(Math.max(a,lo),Math.min(z,hi));
  }
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  for(let p=ov;overlays[p]&&overlays[p][0]<z;p++)cut.push(Math.max(a,overlays[p][0]),Math.min(z,overlays[p][1]));
  cut.sort((x,y)=>x-y);
  let kept=0;
  for(let j=0;j+1<cut.length;j+=2){
   const start=cut[j],end=cut[j+1];if(start===end)continue;
   out.push([start,end,label]);kept+=end-start;
  }
  bytes+=kept;oldBytes+=z-a-kept;bump(counts,name+'.newBytes',kept);
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,out]);
 assert(out.every(([a,z],i)=>a<z&&(!i||out[i-1][1]<=a)));
 if(streamRanges)console.log(row);
 return {verifiedSpans:candidate.length,take:bytes,spans:out.length,oldBytes,assignmentDigest:sha(Buffer.from(row)),
          overlayBytes:overlays.reduce((n,s)=>n+s[1]-s[0],0),local};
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
assert(prior===2370760);
const ownerChecks={};
for(const [type,rows] of ownerEvidence){
 const ordered=[...rows].sort((a,b)=>a[0].localeCompare(b[0]));
 const test=ordered.filter((_,i)=>i%3===2),train=ordered.filter((_,i)=>i%3!==2);
 const summarize=set=>{
  const out={parts:set.length,observations:0,singleTrue:0,allTrue:0,allFalse:0,counts:[],definitionObservations:0,definitionCounts:[]};
  for(const [,n] of set){
   for(const k of ['observations','singleTrue','allTrue','allFalse','definitionObservations'])out[k]+=n[k];
   n.counts.forEach((v,j)=>out.counts[j]=(out.counts[j]??0)+v);
   n.definitionCounts.forEach((v,j)=>out.definitionCounts[j]=(out.definitionCounts[j]??0)+v);
  }
  return out;
 };
 const a=summarize(train),z=summarize(test),t=summarize(ordered);
 const candidates=a.counts.flatMap((x,i)=>x===a.observations?[i]:[]);
 ownerChecks[type]={train:a,holdout:z,total:t,trainBitCandidates:candidates,
    heldoutCounterexamples:candidates.map(i=>[i,z.observations-(z.counts[i]??0)])};
}
if(!streamRanges)console.log(JSON.stringify({counts,variants,shifts,ownerChecks,
    distinctCodesPerActionPosition:Object.values(actions).map(s=>s.size),
    earlierResidual:prior,coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
