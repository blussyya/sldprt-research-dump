'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===17);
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
const refs=['geometry','topology','syntax','attribute','precision','carrier','genericAttribute','storedIds'].map((name,i)=>probe(referenceArgs[i===7?15:2*i],referenceArgs[i===7?16:2*i+1],name));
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
const TYPE={82:['INT_VALUES','d',4,'signedBE32'],83:['REAL_VALUES','f',8,'binary64BE'],
            84:['CHAR_VALUES','c',1,'octet'],98:['UNICODE_VALUES','w',2,'signedBE16CodeUnit']};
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
 const local={},byId=new Map(g.nodes.map(n=>[n.index,n])),schema=new Map(g.edits.map(e=>[e.type,e.fields]));
 const index=g.spans.filter(s=>s.label==='node_index'),candidate=[];
 assert(index.length===g.nodes.length);
 const seen=new Map(),layouts=new Map(g.edits.map(e=>[e.type,e]));
 const rec=new Map(), linksRaw=new Map();
 for(const s of g.spans){
  if(s.node&&(s.label.endsWith('.values')||s.label==='ATTRIBUTE.fields'))rec.set(s.node,s);
  if(s.node&&['ATTRIBUTE.definition','ATTRIB_DEF.identifier','ATTRIB_DEF.fields'].includes(s.label))
   linksRaw.set(s.node+':'+s.label,s);
 }
 const ptr=(p)=>{
  if(p<0||p+2>b.length)return null;
  const q=b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=b.readInt16BE(p+2);
  return hi>0?[hi*32767-q-1,4]:null;
 };
 const links=new Map();
 for(const n of g.nodes){
  if(n.type!==81)continue;
  const def=byId.get(n.values.definition);
  if(def?.type!==80 || byId.get(def.values.identifier)?.type!==79 ||
      !Array.isArray(def.values.fields)||n.length!==def.length)continue;
  for(const [source,field,id] of [[n,'ATTRIBUTE.definition',def.index],[def,'ATTRIB_DEF.identifier',def.values.identifier]]){
   const u=linksRaw.get(source.index+':'+field),w=ptr(u.start);
   assert(w&&w[0]===id&&u.start+w[1]===u.end);
  }
  const kinds=linksRaw.get(def.index+':ATTRIB_DEF.fields');
  assert(kinds.end-kinds.start===def.length&&def.values.fields.every((x,j)=>b[kinds.start+j]===x));
  const s=rec.get(n.index);
  if(!s||!Array.isArray(s.value)||s.value.length!==n.length)continue;
  let p=s.start;
  for(let j=0;j<n.length;j++){
   const w=ptr(p);assert(w&&w[0]===s.value[j]);p+=w[1];
   const target=byId.get(w[0]);
   if(!TYPE[target?.type])continue;
   const map=links.get(w[0])??{};
   bump(map,def.values.fields[j]);links.set(w[0],map);
  }
  assert(p===s.end);
 }
 for(const [i,n] of g.nodes.entries()){
  const t=TYPE[n.type];if(!t)continue;
  const [name,kind,width,label]=t;
  const m=families[name]??={},v=byVersion[r.code]??={},s=rec.get(n.index),idx=index[i];
  const add=(k,a=1)=>{bump(m,k,a);bump(local,name+'.'+k,a);bump(v,name+'.'+k,a);};
  add('nodes');
  const first=!seen.has(n.type);seen.set(n.type,true);
  const e=layouts.get(n.type),fields=schema.get(n.type);
  const afterTag=n.start+2,countAt=first?e.end:afterTag;
  assert.equal(b.readInt16BE(n.start),n.type);
  if(first)assert.equal(e.start,afterTag);
  assert(fields.length===1&&fields[0].name==='values'&&fields[0].kind===kind&&fields[0].count==='*');
  assert(s&&s.label===name+'.values'&&s.kind===kind&&s.start===idx.end&&s.end===n.end);
  const w=ptr(idx.start);assert(w&&w[0]===n.index&&idx.start+w[1]===idx.end);
  assert(countAt+4===idx.start&&b.readInt32BE(countAt)===n.length);
  const next=g.nodes[i+1];
  assert(next ? next.start===s.end&&b.readInt16BE(s.end)===next.type : s.end+4===g.consumed&&b.readInt16BE(s.end)===1&&b.readInt16BE(s.end+2)===1);
  add(first?'firstEditedOrBase':'followingNode');
  if(fields[0].transmit===false){assert(s.end===s.start&&s.value===null);add('notTransmitted');continue;}
  assert.equal(s.end-s.start,n.length*width);
  assert(kind==='c'?typeof s.value==='string':Array.isArray(s.value));
  assert(s.value.length===n.length);
  if(!n.length)add('empty');
  add('units',n.length);add('bytes',s.end-s.start);
  const l=links.get(n.index)??{};
  if(Object.keys(l).length)add('typedDefinitionLinkedNodes');
  else add('withoutGuardedAttributeDefinitionLink');
  if(Object.keys(l).length>1)add('multipleLinkedKindCodes');
  for(const [k,a] of Object.entries(l))add('linkedKind.'+k,a);
  for(let j=0;j<n.length;j++){
   const p=s.start+j*width,raw=kind==='c'?b[p]:kind==='w'?b.readInt16BE(p):kind==='d'?b.readInt32BE(p):b.readDoubleBE(p);
   const expected=kind==='c'?s.value.charCodeAt(j):s.value[j];
   const sentinel=kind==='f'?b.readBigUInt64BE(p)===0xc2bc928f996e0000n:kind!=='c'&&raw===-32764;
   assert(Object.is(expected,sentinel?null:raw));
   if(sentinel)add('readerNullSentinel');
   else if(kind==='f'&&!Number.isFinite(raw))add('nonFinite');
   else if(!raw)add('zeroUnits');
   if(kind==='w'){
    const u=b.readUInt16BE(p);
    if(u>=0xd800&&u<=0xdbff){if(j+1<n.length&&b.readUInt16BE(p+2)>=0xdc00&&b.readUInt16BE(p+2)<=0xdfff)add('pairedHighSurrogate');else add('unpairedHighSurrogate');}
    if(u>=0xdc00&&u<=0xdfff){if(!j||b.readUInt16BE(p-2)<0xd800||b.readUInt16BE(p-2)>0xdbff)add('unpairedLowSurrogate');}
   }
   if(kind==='c'&&raw>=128)add('highOctets');
   if(width>1){
    const le=kind==='w'?b.readInt16LE(p):kind==='d'?b.readInt32LE(p):b.readDoubleLE(p);
    bump(shifts,'oppositeEndianTrials');
    if(Object.is(le,raw))bump(shifts,'oppositeEndianTies');
   }
  }
  for(const d of [-4,-2,2,4]){
   bump(shifts,'shiftedCountTrials');
   if(countAt+d>=0&&countAt+d+4<=b.length&&b.readInt32BE(countAt+d)===n.length)bump(shifts,'shiftedCountTies');
   bump(shifts,'shiftedFullBoundaryTrials');
   const q=ptr(idx.start+d);
   if(n.start+d>=0&&n.start+d+2<=b.length&&b.readInt16BE(n.start+d)===n.type&&q&&q[0]===n.index&&
      idx.start+d+q[1]+n.length*width===n.end)bump(shifts,'shiftedFullBoundaryMatches');
  }
  if(n.length)candidate.push([s.start,s.end,'localValueArray.'+name+'.'+label,name,width]);
 }
 const out=[];let pi=0,ov=0,bytes=0,oldBytes=0;
 for(const [a,z,label,type,width] of candidate){
  while(r.labels[pi][1]<=a)pi++;
  const cut=[a,z];
  for(let p=pi;r.labels[p]&&r.labels[p][0]<z;p++){
   const [lo,hi,k]=r.labels[p];
   if(k!=='plain')cut.push(Math.max(a,lo),Math.min(z,hi));
  }
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  for(let p=ov;overlays[p]&&overlays[p][0]<z;p++)cut.push(Math.max(a,overlays[p][0]),Math.min(z,overlays[p][1]));
  cut.sort((x,y)=>x-y);
  for(let j=0;j+1<cut.length;j+=2){
   const start=cut[j],end=cut[j+1];if(start===end)continue;
   assert((start-a)%width===0&&(end-a)%width===0);
   const n=end-start;
   out.push([start,end,label]);bytes+=n;bump(families[type],'coarseBytes',n);
  }
  const kept=cut.reduce((sum,x,i)=>i%2===0&&i+1<cut.length?sum+cut[i+1]-x:sum,0);
  oldBytes+=z-a-kept;bump(families[type],'retainedBytes',z-a-kept);
 }
 assert(out.every(([a,z],i)=>a<z&&(!i||out[i-1][1]<=a)));
 const row=JSON.stringify([r.h,r.stream,r.frame,out]);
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
assert(prior===3500037);
if(!streamRanges)console.log(JSON.stringify({counts,families,coveredByPrior,shifts,byVersion,
    earlierResidual:prior,coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
