'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC,JOIN,OVER]=process.argv.slice(2,8).map(x=>path.resolve(x));
const ranges=process.argv[8]==='--ranges';
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],counts={},controls={completeWitnessShifts:0,completeWitnessMatches:0,singleNonzeroShifts:0,singleNonzeroMatches:0},outcomes={},families={};
const rangeHash=createHash('sha256');
const evidence=JSON.parse(fs.readFileSync(JOIN));
const priorProof=new Map(evidence.frames.map(x=>[key(x.h,x.stream,x.frame),x]));
const geometry=new Map(fs.readFileSync(OVER,'utf8').trimEnd().split('\n').filter(Boolean).map(line=>{
  const [h,i,j,slots]=JSON.parse(line),k=key(h,i,j),p=priorProof.get(k);
  assert(p&&sha(Buffer.from(line))===p.assignmentDigest&&slots.length===p.spans);
  assert(slots.every((s,m)=>s[0]<s[1]&&(!m||slots[m-1][1]<=s[0])));return [k,slots];
}));
assert(priorProof.size===289&&[0,289].includes(geometry.size));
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
const TYPES={BODY:12,SHELL:13,FACE:14,LOOP:15,EDGE:16,FIN:17,VERTEX:18,REGION:19,POINT:29};
function inspect(b,g,r,prior){
 const d=new DataView(b.buffer,b.byteOffset,b.length),le=g.header.littleEndian;
 assert.equal(g.header.schema,r.schema);
 const readPtr=p=>{
  if(p<0||p+2>b.length)return null;
  const a=d.getInt16(p,le);
  if(a>0)return [a-1,2];
  if(a===0||p+4>b.length)return null;
  const h=d.getInt16(p+2,le);
  return h>0?[h*32767-a-1,4]:null;
 };
 const nodes=new Map(),slots=new Map(),idx=g.spans.filter(s=>s.label==='node_index');
 assert.equal(idx.length,g.nodes.length);
 for(const [i,n] of g.nodes.entries()){
  const q=idx[i],x=readPtr(q.start),t=d.getInt16(n.start,le);
  assert(x&&x[0]===n.index&&q.start+x[1]===q.end&&t===n.type&&q.start>=n.start+2&&q.end<=n.end);
  if(n.name in TYPES)assert.equal(t,TYPES[n.name]);
  assert(!nodes.has(n.index));nodes.set(n.index,n);
 }
 bump(counts,'rawNodeTypeAndIndexReads',nodes.size);
 for(const s of g.spans){
  if(s.start===s.end||!(s.kind==='p'&&typeof s.value==='number'||s.kind==='c'&&s.label==='FIN.sense'))continue;
  const n=nodes.get(s.node);
  if(!n||!(n.name in TYPES))continue;
  const k=s.label.slice(n.name.length+1);
  assert.equal(n.name+'.'+k,s.label);
  assert(s.start>=n.start&&s.end<=n.end);
  if(!slots.has(n.index))slots.set(n.index,new Map());
  assert(!slots.get(n.index).has(k));slots.get(n.index).set(k,s);
 }
 const typed=(id,name)=>{
  const n=nodes.get(id);
  return n?.type===TYPES[name]&&n.name===name?n:null;
 };
 function chain(start,name,next,guard,closed=false){
  if(!start)return null;
  const seen=new Set(),out=[];
  for(let id=start;id;){
   if(seen.has(id))return closed&&id===start?out:null;
   const n=typed(id,name);
   if(!n||!guard(n)||!Number.isInteger(n.values[next]))return null;
   seen.add(id);out.push(n);id=n.values[next];
  }
  return closed?null:out;
 }
 const uses=new Map(),frame={},refusalReasons={};
 const note=(kind,why)=>{bump(outcomes,kind+'.'+why);bump(refusalReasons,kind+'.'+why);};
 function slot(n,k){
  const s=slots.get(n.index)?.get(k);
  assert(s&&s.value===n.values[k]);
  if(s.kind==='c'){assert(s.end===s.start+1&&b[s.start]===s.value.charCodeAt(0));return [s,s.value,1];}
  const raw=readPtr(s.start);
  assert(raw&&raw[0]===s.value&&s.start+raw[1]===s.end);
  if(raw[0]===0)assert(raw[1]===2&&d.getInt16(s.start,le)===1);
  return [s,...raw];
 }
 const fields=(n,ks)=>ks.map(k=>[n,k]);
 function confirm(name,group){
  const witness=group.map(([n,k,mode])=>[...slot(n,k),mode]);
  assert(witness.length>=2);
  for(const a of [-4,-2,2,4]){
   bump(controls,'completeWitnessShifts');
   if(witness.every(([s,id,w])=>{
    const p=s.start+a;
    if(s.kind==='c')return b[p]===id.charCodeAt(0);
    const x=readPtr(p);return x?.[0]===id&&x[1]===w;
   }))bump(controls,'completeWitnessMatches');
  }
  bump(outcomes,name+'.checked');bump(frame,name);
  for(const [s,id,w,mode] of witness){
   if(s.kind==='c')continue;
   const label='localTopology.'+s.label+(mode??'');
   const x=[s.start,s.end,label,s.node,name];
   const old=uses.get(s.start);
   if(old){assert(old[1]===x[1]&&old[2]===x[2]);continue;}
   uses.set(s.start,x);
   bump(families,label,s.end-s.start);
   bump(counts,w===2?'shortPointerSlots':'longPointerSlots');
   if(id===0)bump(counts,'literalNullPointerSlots');
   else for(const q of [-4,-2,2,4]){
    const other=readPtr(s.start+q);
    bump(controls,'singleNonzeroShifts');
    if(other?.[0]===id&&other[1]===w)bump(controls,'singleNonzeroMatches');
   }
  }
 }
 const bodyRegion=new Map(),shellChecked=new Set();
 for(const n of g.nodes){
  if(n.type!==TYPES.BODY)continue;
  const v=n.values;
  if(!v.region){note('bodyRegion','nullRoot');continue;}
  const rs=chain(v.region,'REGION','next',x=>x.values.body===n.index);
  if(!rs||!rs.every((r,i)=>r.values.previous===(rs[i-1]?.index??0))){note('bodyRegion','chainOrBacklink');continue;}
  confirm('bodyRegion',[[n,'region'],...rs.flatMap(r=>fields(r,['body','next','previous']))]);
  for(const r of rs){assert(!bodyRegion.has(r.index));bodyRegion.set(r.index,n);}
 }
 for(const n of g.nodes){
  if(n.type!==TYPES.REGION)continue;
  if(!n.values.shell){note('regionShell','nullRoot');continue;}
  const body=bodyRegion.get(n.index);
  if(!body){note('regionShell','unprovedRegionBodyChain');continue;}
  const ss=chain(n.values.shell,'SHELL','next',s=>s.values.region===n.index&&
                (s.values.body===0||s.values.body===body.index));
  if(!ss){note('regionShell','chainOrOwner');continue;}
  confirm('regionShell',[[n,'shell'],...ss.flatMap(s=>[
    ...fields(s,['region','next']),[s,'body',s.values.body===0?'.nullDirectOwner':'']])]);
  for(const s of ss){
   assert(!shellChecked.has(s.index));shellChecked.add(s.index);
   if(s.values.body===0)bump(outcomes,'shellDirectOwner.literalNull');
   else bump(outcomes,'shellDirectOwner.nonNullChecked');
  }
 }
 for(const n of g.nodes){
  const v=n.values;
  if(n.type===TYPES.SHELL&&!shellChecked.has(n.index)){
   note('shellRegion',v.region?'unprovedReciprocalRegion':'nullRoot');
   if(v.body===0){
    slot(n,'body');
    bump(outcomes,'shellDirectOwner.literalNullWithoutWitness');
   }
  }
  if(n.type===TYPES.FACE){
   if(!v.loop){note('faceLoop','nullRoot');continue;}
   const ls=chain(v.loop,'LOOP','next',x=>x.values.face===n.index);
   if(!ls){note('faceLoop','chainOrBacklink');continue;}
   confirm('faceLoop',[[n,'loop'],...ls.flatMap(x=>fields(x,['face','next']))]);
  }
  if(n.type===TYPES.LOOP){
   if(!v.fin){note('loopFin','nullRoot');continue;}
   const fs=chain(v.fin,'FIN','forward',x=>x.values.loop===n.index,true);
   if(!fs||!fs.every((x,j)=>x.values.backward===fs[(j+fs.length-1)%fs.length].index)){
    note('loopFin','ringOrBacklink');continue;
   }
   confirm('loopFin',[[n,'fin'],...fs.flatMap(x=>fields(x,['loop','forward','backward']))]);
  }
  if(n.type===TYPES.EDGE){
   if(!v.fin){note('edgeFin','nullRoot');continue;}
   const fs=chain(v.fin,'FIN','other',x=>x.values.edge===n.index,true);
   if(!fs||fs.length!==2||fs[0].values.sense!=='+'||fs[1].values.sense!=='-'){
    note('edgeFin','pairOrSense');continue;
   }
   confirm('edgeFin',[[n,'fin'],...fs.flatMap(x=>fields(x,['edge','other','sense']))]);
  }
  if(n.type===TYPES.VERTEX){
   if(!v.point)note('vertexPoint','nullRoot');
   else{
    const p=typed(v.point,'POINT');
    if(p?.values.owner===n.index)confirm('vertexPoint',[[n,'point'],[p,'owner']]);
    else note('vertexPoint','pointOwner');
   }
   if(!v.fin)note('vertexFin','nullRoot');
   else{
    const fs=chain(v.fin,'FIN','next_at_vx',x=>x.values.vertex===n.index);
    if(fs)confirm('vertexFin',[[n,'fin'],...fs.flatMap(x=>fields(x,['vertex','next_at_vx']))]);
    else note('vertexFin','chainOrBacklink');
   }
  }
 }
 const picked=[...uses.values()].sort((a,b)=>a[0]-b[0]);
 assert(picked.every((p,j)=>!j||picked[j-1][1]<=p[0]));
 const overlay=geometry.get(key(r.h,r.stream,r.frame))??[];
 geometry.delete(key(r.h,r.stream,r.frame));
 let oldPos=0,geomBytes=0;
 for(const [u,v] of overlay){
   while(oldPos<r.labels.length&&r.labels[oldPos][1]<=u)oldPos++;
   const [lo,hi,label]=r.labels[oldPos];
   assert(lo<=u&&v<=hi&&label==='plain');
   geomBytes+=v-u;
 }
 bump(counts,'verifiedGeometryOverlayBytes',geomBytes);
 let k=0,ol=0,bytes=0,kept=0;
 const edits=[],retained={};
 for(const x of picked){
  const [a,z,label,node,method]=x;
  while(k<r.labels.length&&r.labels[k][1]<=a)k++;
  const [lo,hi,old]=r.labels[k];
  assert(lo<=a&&z<=hi);
  while(ol<overlay.length&&overlay[ol][1]<=a)ol++;
  const collision=overlay[ol]?.[0]<z;
  bytes+=z-a;
  if(old!=='plain'||collision){
    bump(retained,collision?'EXP1670 geometry overlay':old,z-a);
    kept+=z-a;
    continue;
  }
  edits.push([a,z,label,node,method]);
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,edits]),assignmentDigest=sha(Buffer.from(row));
 if(ranges)console.log(row);
 return {take:bytes-kept,spans:edits.length,verifiedBytes:bytes,verifiedSpans:picked.length,geometryOverlayBytes:geomBytes,
         retained,countByWitness:frame,refusalReasons,assignmentDigest};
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
    const k=key(h,t.stream,t.frame),reference=priorProof.get(k);
    assert(reference&&reference.streamDigest===proof.streamDigest&&reference.expandedDigest===proof.expandedDigest
           &&reference.code===proof.code&&reference.config===proof.config&&reference.bytes===proof.bytes);
    assert.deepEqual(reference.offsets,proof.offsets);
    priorProof.delete(k);
    const q=inspect(xt,g,t,reference);
    bump(counts,'mappedSpans',q.spans);bump(counts,'mappedPlainBytes',q.take);
    bump(counts,'verifiedReciprocalBytes',q.verifiedBytes);
    bump(counts,'verifiedReciprocalSpans',q.verifiedSpans);
    if(q.spans)bump(counts,'framesWithReciprocalSpans');
    frames.push({...proof,byteOrder:g.header.littleEndian?'le':'be',...q,remainderPlain:prior-q.take,remainderPlainWithGeometry:prior-q.take-q.geometryOverlayBytes});
  }
}
assert(!targets.size&&!priorProof.size&&!geometry.size&&frames.length===289);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
for(const r of frames)if(r.assignmentDigest)rangeHash.update(r.assignmentDigest+'\n');
if(!ranges)console.log(JSON.stringify({counts,outcomes,families,controls,
    orderedAssignmentDigest:rangeHash.digest('hex'),frames}));
