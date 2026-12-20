'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===26);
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
const LINK=['next','previous','next_of_type','previous_of_type'];
const fixedSource=fs.readFileSync(referenceArgs[25],'utf8')
   .split('const FIXED=[')[1].split(']')[0];
const FIXED=new Set([...fixedSource.matchAll(/'([^']+)'/g)].map(v=>sha(Buffer.from(v[1],'ascii'))));
assert.equal(FIXED.size,4);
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
 const P=new Map(g.nodes.map(n=>[n.index,n])),fields=new Map(),is=g.spans.filter(s=>s.label==='node_index');
 const idx=new Map(g.nodes.map((n,i)=>[n.index,is[i]])),shape=new Map(g.edits.map(e=>[e.type,e.fields]));
 assert(is.length===g.nodes.length);
 for(const s of g.spans){
  if(!s.node)continue;
  const n=P.get(s.node),f=s.label.slice(n.name.length+1);
  if(!(n.type===79&&f==='string'||n.type===80&&f==='identifier'||n.type===81&&['owner','definition',...LINK].includes(f)||f==='attributes_groups'))continue;
  const row=fields.get(n.index)??new Map();assert(!row.has(f));row.set(f,s);fields.set(n.index,row);
 }
 const field=(n,f)=>n&&fields.get(n.index)?.get(f);
 function ptr(p){
  if(p<0||p+2>b.length)return null;
  const q=b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=b.readInt16BE(p+2);return hi>0?[hi*32767-q-1,4]:null;
 }
 const checked=new Set();
 function node(n){
  if(checked.has(n.index))return;
  const a=idx.get(n.index),q=ptr(a.start);
  assert(q&&q[0]===n.index&&q[1]===a.end-a.start&&a.value===n.index&&b.readInt16BE(n.start)===n.type);
  checked.add(n.index);
 }
 function word(n,f){
  const s=field(n,f);
  if(!s)return null;
  const q=ptr(s.start),a=idx.get(n.index);
  assert(q&&q[0]===s.value&&s.value===n.values[f]&&s.start+q[1]===s.end&&s.kind==='p'&&s.start>=a.end&&s.end<=n.end);
  assert(shape.get(n.type).some(x=>x.name===f&&x.kind==='p'&&x.count===1));
  if(!q[0])assert(q[1]===2&&b.readInt16BE(s.start)===1);
  node(n);return {s,id:q[0],width:q[1]};
 }
 const refsByAttribute=new Map(),defs=new Map(),cohort=new Map(),local={},candidate=[];
 for(const n of g.nodes){
  if(n.type!==80)continue;
  const x=P.get(word(n,'identifier')?.id);
  if(x?.type!==79){bump(counts,'unboundDefinitionIdentifier');continue;}
  node(x);
  const s=field(x,'string');
  assert(s&&s.kind==='c'&&s.start===idx.get(x.index).end&&s.end===x.end&&s.end-s.start===x.length);
  assert(s.end-s.start===s.value.length&&b.subarray(s.start,s.end).equals(Buffer.from(s.value,'latin1')));
  defs.set(n.index,FIXED.has(sha(b.subarray(s.start,s.end)))?'priorFixedSubset':'otherTypedDefinition');
 }
 for(const n of g.nodes){
  if(n.type!==81)continue;
  const def=word(n,'definition'),o=word(n,'owner');
  if(!def||!defs.has(def.id)){bump(counts,'attributeWithoutCheckedDefinition');continue;}
  const slots=Object.fromEntries(LINK.map(f=>[f,word(n,f)]));
  for(const f of LINK)if(!slots[f])bump(counts,f+'.absentDeclaredSlot');
  const x={n,def: def.id,own:o?.id,slots};
  refsByAttribute.set(n.index,x);cohort.set(n.index,defs.get(x.def));
 }
 const owners=new Set(),groups=new Map(),typeMembers=new Set();
 function use(n,f,w,role,group){
  candidate.push([w.s.start,w.s.end,'localAttributeChain.'+n.name+'.'+f+'.'+role,n.name+'.'+f,group]);
  bump(counts,n.name+'.'+f+'.'+group+'.'+role);
  bump(local,n.name+'.'+f+'.'+role);
  for(const d of [-4,-2,2,4]){
   bump(shifts,'jointTrials');
   const a=idx.get(n.index),q=ptr(a.start+d),v=ptr(w.s.start+d);
   if(n.start+d>=0&&n.start+d+2<=b.length&&b.readInt16BE(n.start+d)===n.type&&q?.[0]===n.index&&v?.[0]===w.id&&v[1]===w.width)bump(shifts,'jointMatches');
   if(w.s.start+d>=a.end&&w.s.end+d<=n.end){
    bump(shifts,w.id?'nonNullFieldTrials':'nullFieldTrials');
    if(v?.[0]===w.id&&v[1]===w.width)bump(shifts,w.id?'nonNullFieldMatches':'nullFieldMatches');
   }
  }
 }
 for(const o of g.nodes){
  if(o.type===81||!field(o,'attributes_groups'))continue;
  const h=word(o,'attributes_groups');
  if(!h.id){
   if(o.type===16)use(o,'attributes_groups',h,'literalNull','edgeHead');
   continue;
  }
  const seen=new Set(),members=[];let cur=h.id,prev=0;
  while(cur){
   const a=refsByAttribute.get(cur);
   if(!a||seen.has(cur)||a.own!==o.index||a.slots.previous?.id!==prev||!a.slots.next)break;
   seen.add(cur);members.push(a);prev=cur;cur=a.slots.next.id;
  }
  if(cur){
   bump(counts,'ownerChainRefused');if(o.type===16)bump(counts,'EDGE.attributeHeadRefused');
   continue;
  }
  bump(counts,'completeOwnerChains');
  if(o.type===16)use(o,'attributes_groups',h,'checkedOwnedHead','edgeHead');
  for(const a of members){assert(!owners.has(a.n.index));owners.add(a.n.index);}
 }
 for(const a of refsByAttribute.values()){
  if(a.slots.previous_of_type?.id!==0)continue;
  const seen=new Set(),members=[];let cur=a.n.index,prev=0;
  while(cur){
   const x=refsByAttribute.get(cur);
   if(!x||seen.has(cur)||x.def!==a.def||!owners.has(cur)||x.slots.previous_of_type?.id!==prev||!x.slots.next_of_type)break;
   seen.add(cur);members.push(x);prev=cur;cur=x.slots.next_of_type.id;
  }
  if(cur){bump(counts,'definitionChainRefused');continue;}
  bump(counts,'completeDefinitionChains');
  for(const x of members){assert(!typeMembers.has(x.n.index));typeMembers.add(x.n.index);}
 }
 for(const a of refsByAttribute.values()){
  const id=a.n.index,group=cohort.get(id);
  bump(counts,group+'.attributes');
  if(!owners.has(id))bump(counts,group+'.ownerChainMissing');
  if(!typeMembers.has(id))bump(counts,group+'.definitionChainMissing');
  for(const f of LINK){
   const w=a.slots[f];
   if(!w)continue;
   const chain=f.endsWith('_of_type')?typeMembers:owners;
   if(!w.id)use(a.n,f,w,chain.has(id)?'literalNullCheckedEndpoint':'literalNullOnly',group);
   else if(!chain.has(id))bump(counts,group+'.'+f+'.nonNullRefused');
   else{
    const q=refsByAttribute.get(w.id);assert(q);
    if(f.endsWith('_of_type')&&a.own!==q.own)bump(counts,group+'.crossOwnerDefinitionLinks');
    use(a.n,f,w,f.endsWith('_of_type')?'reciprocalSameDefinition':'reciprocalSameOwner',group);
   }
  }
 }
 const out=[];let pi=0,ov=0,bytes=0,oldBytes=0;
 candidate.sort((a,b)=>a[0]-b[0]);
 for(const [a,z,label,name,group] of candidate){
  while(r.labels[pi][1]<=a)pi++;
  const [lo,hi,known]=r.labels[pi];assert(lo<=a&&z<=hi);
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  if(known!=='plain'||overlays[ov]?.[0]<z){
   if(known==='plain')assert(overlays[ov][0]<=a&&z<=overlays[ov][1]);
   oldBytes+=z-a;bump(counts,name+'.retainedBytes',z-a);continue;
  }
  bytes+=z-a;bump(counts,name+'.'+group+'.newBytes',z-a);
  out.push([a,z,label]);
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
assert(prior===2020130);
if(!streamRanges)console.log(JSON.stringify({counts,shifts,earlierResidual:prior,
    coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
