'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===13);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],counts={},rejected={},families={},coveredByPrior={},payloadTargets={},nullKinds={},unresolvedAttributeSlots={},controls={
  uniformShiftTrials:0,uniformShiftMatches:0,singleSlotShiftTrials:0,singleSlotShiftMatches:0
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
const refs=['geometry','topology','syntax','attribute','precision','carrier'].map((name,i)=>probe(referenceArgs[2*i],referenceArgs[2*i+1],name));
const chart=new Map(JSON.parse(fs.readFileSync(referenceArgs[12])).frames.map(x=>[key(x.h,x.stream,x.frame),x]));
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
const FIXED=['BODY_IN_LIGHTWEIGHT_PERM','FACE_ID_2001','EDGE_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID']
  .map(t=>Buffer.from(t,'ascii'));
const VALUE={82:'INT_VALUES',83:'REAL_VALUES',84:'CHAR_VALUES',85:'POINT_VALUES',86:'VECTOR_VALUES',
             87:'AXIS_VALUES',88:'TAG_VALUES',89:'DIRECTION_VALUES',98:'UNICODE_VALUES'};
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
 const P0=new Map(g.nodes.map(n=>[n.index,n])),schema=new Map(g.edits.map(e=>[e.type,e.fields]));
 const pointerAt=p=>{
  if(p<0||p+2>b.length)return null;
  const a=b.readInt16BE(p);
  if(a>0)return [a-1,2];
  if(a===0||p+4>b.length)return null;
  const q=b.readInt16BE(p+2);
  return q>0?[32767*q-a-1,4]:null;
 };
 const indexSpans=g.spans.filter(s=>s.label==='node_index');
 assert(indexSpans.length===g.nodes.length);
 const checkedNode=new Set();
 function checkNode(n){
  if(checkedNode.has(n.index))return;
  const s=indexSpans[indexOf.get(n.index)],v=pointerAt(s.start);
  assert(s.value===n.index&&v&&v[0]===n.index&&s.start+v[1]===s.end&&
         s.start>=n.start+2&&s.end<=n.end&&b.readInt16BE(n.start)===n.type);
  if(n.length!==null){
   assert(s.start-4>=n.start+2&&b.readInt32BE(s.start-4)===n.length);
   bump(counts,'checkedRawArrayLengths');
  }
  checkedNode.add(n.index);
  bump(counts,'checkedRawNodeTypesAndIndices');
 }
 const indexOf=new Map(g.nodes.map((n,i)=>[n.index,i]));
 const fields=new Map();
 const want={79:['string'],80:['identifier','fields'],81:['definition','owner','next','previous','next_of_type','previous_of_type','fields']};
 for(const s of g.spans){
  if(!s.node)continue;
  const n=P0.get(s.node),slot=s.label.slice(n.name.length+1);
  if(!(want[n.type]?.includes(slot)||slot==='attributes_groups'||slot==='values'&&VALUE[n.type]))continue;
  const m=fields.get(n.index)??new Map();
  assert(!m.has(slot)&&s.label===n.name+'.'+slot&&s.start>=n.start&&s.end<=n.end);
  m.set(slot,s);fields.set(n.index,m);
 }
 const pick=(n,k)=>fields.get(n.index)?.get(k);
 const local={}, frameRefusals={}, uses=new Map(), nodeAttrs=g.nodes.filter(n=>n.type===81);
 const typed=(i,type)=>P0.get(i)?.type===type?P0.get(i):null;
 function miss(q){bump(rejected,q);bump(frameRefusals,q);}
 function pwords(n,slot){
  checkNode(n);
  const s=pick(n,slot);
  if(!s)return null;
  assert(s.kind==='p');
  const values=Array.isArray(s.value)?s.value:[s.value];
  let p=s.start;
  const words=[];
  for(const id of values){
   const a=pointerAt(p);
   assert(a&&id===a[0]&&p+a[1]<=s.end);
   if(id===0)assert(a[1]===2&&b.readInt16BE(p)===1);
   words.push([p,p+a[1],id]);
   p+=a[1];
  }
  assert(p===s.end&&JSON.stringify(s.value)===JSON.stringify(n.values[slot]));
  return words;
 }
 const ptr=(n,k)=>{
  const a=pwords(n,k);
  assert(a?.length===1);return a[0];
 };
 function emit(a,z,label){
  if(a===z)return;
  assert(0<=a&&a<z&&z<=b.length);
  const x=[a,z,'localAttributeTransport.'+label],old=uses.get(a);
  if(old)assert.deepEqual(x,old);
  else uses.set(a,x);
 }
 function exactRef(word,role){
  emit(word[0],word[1],role);
  bump(counts,word[1]-word[0]===2?'shortTransportRefs':'longTransportRefs');
  if(word[2]===0){bump(counts,'literalNullTransportRefs');return;}
  for(const delta of [-4,-2,2,4]){
   const w=pointerAt(word[0]+delta);
   bump(controls,'singleSlotShiftTrials');
   if(w?.[0]===word[2]&&w[1]===word[1]-word[0])bump(controls,'singleSlotShiftMatches');
  }
 }
 function control(group){
  assert(group.length>=2);
  for(const delta of [-4,-2,2,4]){
   bump(controls,'uniformShiftTrials');
   if(group.every(([a,z,id])=>{
    const w=pointerAt(a+delta);return w?.[0]===id&&w[1]===z-a;
   }))bump(controls,'uniformShiftMatches');
  }
 }
 const definitions=new Map(),defFaults=new Map(),attrs=new Map(),ownerGroups=new Set(),usedDefs=new Set();
 function defRecord(index){
  if(definitions.has(index))return definitions.get(index);
  const n=typed(index,80);
  if(!n)return null;
  const w=ptr(n,'identifier'),id=typed(w[2],79);
  if(!id){
   defFaults.set(index,!w[2]?'definitionIdentifierRawNull':P0.has(w[2])?'definitionIdentifierWrongTargetType':'definitionIdentifierOutsideTransmit');
   definitions.set(index,null);return null;
  }
  checkNode(id);
  const st=pick(id,'string'),kinds=pick(n,'fields');
  if(!st||st.kind!=='c'||typeof st.value!=='string'||st.end-st.start!==st.value.length||st.start===st.end||
     !kinds||kinds.kind!=='u'||!Array.isArray(kinds.value)||kinds.value.length!==n.length||
     kinds.end-kinds.start!==kinds.value.length){
    defFaults.set(index,'definitionIdentifierOrKindsWidthUnproved');
    definitions.set(index,null);return null;
  }
  const raw=b.subarray(st.start,st.end);
  assert(raw.equals(Buffer.from(st.value,'latin1')));
  for(const [j,x] of kinds.value.entries())assert(x===b[kinds.start+j]);
  const out={n,id,w,st,kinds,fixed:FIXED.some(a=>a.equals(raw))};
  definitions.set(index,out);
  return out;
 }
 for(const n of nodeAttrs){
  const [a,z,id]=ptr(n,'definition'),definition=defRecord(id);
  bump(counts,'rawAttributes');
  if(!definition){
   miss(!id?'nullDefinition':typed(id,80)?defFaults.get(id)??'definitionWithoutLocalIdentifierOrKindLayout':
        P0.has(id)?'definitionWrongTargetType':'definitionOutsideTransmit');
   if(!id)emit(a,z,'ATTRIBUTE.definition.rawNull');
   continue;
  }
  if(definition.fixed){bump(counts,'fixedNamesExcluded');attrs.set(n.index,{n,definition,usable:true});continue;}
  const valueWords=pwords(n,'fields');
  if(!valueWords||valueWords.length!==n.length||n.length!==definition.n.length){
   miss('definitionAndAttributeArrayLengthDisagree');continue;
  }
  attrs.set(n.index,{n,definition,usable:true});
  bump(counts,'genericAttributesWithDeclaration');
  control([[a,z,id],definition.w]);
  exactRef([a,z,id],'ATTRIBUTE.definition.localATTRIB_DEF');
  if(!usedDefs.has(definition.n.index)){
   usedDefs.add(definition.n.index);
   exactRef(definition.w,'ATTRIB_DEF.identifier.localATT_DEF_ID');
   emit(definition.st.start,definition.st.end,'ATT_DEF_ID.string.countedIdentifierStorage');
   emit(definition.kinds.start,definition.kinds.end,'ATTRIB_DEF.fields.literalKindCodeArray');
  }
  for(const [j,w] of valueWords.entries()){
   if(w[2]===0){
    bump(counts,'genericNullValueRefs');bump(nullKinds,definition.kinds.value[j]);
    exactRef(w,'ATTRIBUTE.fields.rawNull');continue;
   }
   const t=P0.get(w[2]),name=VALUE[t?.type];
   if(!t){miss('valuePointerOutsideTransmit');continue;}
   if(!name||t.name!==name){miss('valueTargetNotAllowlistedTransportNode');continue;}
   checkNode(t);
   const v=pick(t,'values'),layout=schema.get(t.type)?.find(f=>f.name==='values');
   if(!v||!layout||layout.count!=='*'||t.length===null||v.kind!==layout.kind){
    miss('valueTargetUnprovedCountedLayout');continue;
   }
   const width={c:1,w:2,d:4,f:8,v:24}[layout.kind];
   if(!width||t.length*width!==v.end-v.start){miss('valueTargetWidthDisagrees');continue;}
   bump(payloadTargets,definition.kinds.value[j]+':'+name);
   bump(counts,'genericTypedValueRefs');
   control([[a,z,id],definition.w,w]);
   exactRef(w,'ATTRIBUTE.fields.local'+name+'Ref');
  }
 }
 for(const o of P0.values()){
  if(o.type===81||!o.values.attributes_groups)continue;
  const head=typed(o.values.attributes_groups,81);
  if(!head)continue;
  const list=[],seen=new Set();let prev=0,cur=head.index;
  while(cur){
   const a=attrs.get(cur);
   if(!a?.usable||seen.has(cur)||a.n.values.owner!==o.index||a.n.values.previous!==prev)break;
   seen.add(cur);list.push(a);prev=cur;cur=a.n.values.next;
  }
  if(cur){miss('ownerChainNotCompleteReciprocalLocal');continue;}
  const generic=list.filter(x=>!x.definition.fixed);
  if(!generic.length)continue;
  checkNode(o);
  const first=ptr(o,'attributes_groups');
  assert(first[2]===head.index);
  const refs=list.flatMap(({n})=>['owner','previous','next'].map(slot=>ptr(n,slot)));
  control([first,...refs]);
  bump(counts,'checkedGenericOwnerChains');
  exactRef(first,o.name+'.attributes_groups.localAttributeHead');
  for(const {n} of generic){
   assert(!ownerGroups.has(n.index));ownerGroups.add(n.index);
   for(const slot of ['owner','previous','next'])exactRef(ptr(n,slot),'ATTRIBUTE.'+slot+'.reciprocalOwnerChain');
  }
 }
 for(const [id,a] of attrs){
  if(a.definition.fixed)continue;
  if(!ownerGroups.has(id)){
   const o=ptr(a.n,'owner');
   if(!o[2]){bump(counts,'genericNullOwners');emit(o[0],o[1],'ATTRIBUTE.owner.rawNull');}
   else miss(P0.has(o[2])?'genericOwnerWithoutCompleteReciprocalChain':'genericOwnerOutsideTransmit');
  }
 }
 const typeChecked=new Set();
 for(const a of attrs.values()){
  if(a.definition.fixed||a.n.values.previous_of_type)continue;
  const list=[],seen=new Set();let last=0,cur=a.n.index;
  while(cur){
   const x=attrs.get(cur);
   if(!x?.usable||x.definition.n.index!==a.definition.n.index||
      !ownerGroups.has(cur)||x.n.values.previous_of_type!==last||seen.has(cur))break;
   seen.add(cur);list.push(x.n);last=cur;cur=x.n.values.next_of_type;
  }
  if(cur){miss('sameDefinitionChainNotCompleteReciprocalLocal');continue;}
  const refs=list.flatMap(n=>['previous_of_type','next_of_type'].map(slot=>ptr(n,slot)));
  control([a.definition.w,...refs]);
  bump(counts,'checkedGenericSameDefinitionChains');
  for(const n of list){
   assert(!typeChecked.has(n.index));typeChecked.add(n.index);
   for(const slot of ['previous_of_type','next_of_type'])exactRef(ptr(n,slot),'ATTRIBUTE.'+slot+'.reciprocalDefinitionChain');
  }
 }
 for(const a of attrs.values())if(!a.definition.fixed&&!typeChecked.has(a.n.index))
  miss('genericAttributeWithoutAnchoredDefinitionChain');
 bump(counts,'unresolvedAllNativePointers',g.unresolved.length);
 for(const x of g.unresolved){
  const n=P0.get(x.from);
  if(![79,80,81].includes(n?.type))continue;
  const group=n.type===81?(attrs.get(n.index)?.definition.fixed?'excludedFixedName':'genericOrUnbound'):'declarationOrIdentifier';
  const recognized=['definition','identifier','owner','next','previous','next_of_type','previous_of_type','field_names','fields'];
  bump(unresolvedAttributeSlots,group+':'+n.name+'.'+(recognized.includes(x.field)?x.field:'otherDeclaredSlot'));
  bump(counts,'unresolvedAttributeNodePointers');
 }
 bump(counts,'genericOwnerBacklinks',ownerGroups.size);
 bump(counts,'genericDefinitionChainMembers',typeChecked.size);
 const spans=[...uses.values()].sort((a,b)=>a[0]-b[0]);
 assert(spans.every(([a,z],i)=>a<z&&(!i||spans[i-1][1]<=a)));
 let prior=0,ov=0,bytes=0,oldBytes=0;
 const out=[];
 for(const [a,z,label] of spans){
  while(r.labels[prior][1]<=a)prior++;
  const [lo,hi,old]=r.labels[prior];
  assert(lo<=a&&z<=hi);
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  if(old!=='plain'||overlays[ov]?.[0]<z){
   if(old==='plain')assert(overlays[ov][0]<=a&&z<=overlays[ov][1]);
   bump(coveredByPrior,old==='plain'?overlays[ov][2]:old,z-a);
   oldBytes+=z-a;continue;
  }
  out.push([a,z,label]);bytes+=z-a;bump(families,label,z-a);bump(local,label,z-a);
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,out]);
 if(streamRanges)console.log(row);
 return {verifiedSpans:spans.length,take:bytes,spans:out.length,oldBytes,assignmentDigest:sha(Buffer.from(row)),
          overlayBytes:overlays.reduce((n,s)=>n+s[1]-s[0],0),frameRefusals,local,
          ownerLinks:ownerGroups.size,typeLinks:typeChecked.size};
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
if(!streamRanges)console.log(JSON.stringify({counts,rejected,families,coveredByPrior,payloadTargets,nullKinds,unresolvedAttributeSlots,controls,
    earlierResidual:prior,coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
