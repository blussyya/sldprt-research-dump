'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===32);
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
refs.push(probe(referenceArgs[29],referenceArgs[30],'attributeTypeIds'));
const roleBytes=fs.readFileSync(referenceArgs[31]);
assert.equal(sha(roleBytes),'b60953ac8b6f88de30ca1d5f5596733f707a1c5286cb2ad75cbe66e5ed502942');
const known1714=new Map(JSON.parse(roleBytes).map(([h,i,j,s])=>[h+':'+i+':'+j,s]));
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
const memberTypes={12:['edge','vertex'],13:['body','region'],14:['shell','front_shell'],15:['face'],
16:['owner','previous','next','fin','curve'],17:['edge','other','loop','curve','vertex','sense'],
18:['owner','previous','next','point'],19:['body'],29:['owner','pvec'],30:['owner','sense','direction','pvec']};
function integerBits(bits){
 const x=bits>>52n&2047n;
 assert(x!==2047n);
 const mantissa=(bits&((1n<<52n)-1n))+(x===0n?0n:1n<<52n);
 return (bits>>63n?-mantissa:mantissa)<<(x===0n?0n:x-1n);
}
const dot=(a,b)=>a.reduce((sum,x,i)=>sum+x*b[i],0n);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const minus=(a,b)=>a.map((x,i)=>x-b[i]);
const allZero=x=>x.every(v=>v===0n);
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
 const ext=known1714.get(r.h.slice(0,8)+':'+r.stream+':'+r.frame)??[];
 const oldOwner=new Map(ext.filter(x=>x[2].startsWith('localLINE.owner.')).map(x=>[x[0],x]));
 const P=new Map(g.nodes.map(n=>[n.index,n])),fields=new Map(),is=g.spans.filter(s=>s.label==='node_index'),shape=new Map(g.edits.map(e=>[e.type,e.fields]));
 const idx=new Map(g.nodes.map((n,i)=>[n.index,is[i]]));
 assert(is.length===g.nodes.length);
 for(const s of g.spans){
  if(!s.node)continue;
  const n=P.get(s.node),f=s.label.slice(n.name.length+1);
  if(!memberTypes[n.type]?.includes(f))continue;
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
  const s=field(n,f);if(!s)return undefined;
  const q=ptr(s.start),a=idx.get(n.index);
  assert(q&&q[0]===s.value&&s.value===n.values[f]&&s.start+q[1]===s.end&&s.kind==='p'&&s.start>=a.end&&s.end<=n.end);
  assert(shape.get(n.type).some(x=>x.name===f&&x.kind==='p'&&x.count===1));
  if(!q[0])assert(q[1]===2&&b.readInt16BE(s.start)===1);
  node(n);return q[0];
 }
 function chr(n,f){
  const s=field(n,f);
  if(!s)return undefined;
  assert(s.kind==='c'&&s.end-s.start===1&&s.value===String.fromCharCode(b[s.start])&&s.value===n.values[f]);
  assert(shape.get(n.type).some(x=>x.name===f&&x.kind==='c'&&x.count===1));node(n);
  return s.value;
 }
 function vec(n,f){
  const s=field(n,f);
  if(!s||s.kind!=='v'||s.end-s.start!==24||!Array.isArray(s.value)||s.value.length!==3)return null;
  const x=[0,8,16].map((j,i)=>{const v=b.readDoubleBE(s.start+j);return Number.isFinite(v)&&v!==-3.14158e13&&Object.is(v,s.value[i])?integerBits(b.readBigUInt64BE(s.start+j)):null;});
  node(n);return x.some(u=>u===null)?null:x;
 }
 const edges=new Map(),vertices=new Map(),primary=new Map();
 for(const n of g.nodes){
  if(n.type===16){const c=word(n,'curve');if(c)primary.set(c,(primary.get(c)??0)+1);}
  if(n.type!==12)continue;
  for(const [f,type,out] of [['edge',16,edges],['vertex',18,vertices]]){
   const members=[],seen=new Set();let p=word(n,f),back=0,failed=false;
   while(p){
    const e=P.get(p);
    if(e?.type!==type||seen.has(p)||word(e,'owner')!==n.index||word(e,'previous')!==back){failed=true;break;}
    seen.add(p);members.push(e);back=p;p=word(e,'next');
    if(p===undefined){failed=true;break;}
   }
   if(failed){bump(counts,'bodyRosterRefused.'+f);continue;}
   for(const e of members){assert(!out.has(e.index));out.set(e.index,n.index);}
  }
 }
 function finBody(f,body){
  const l0=word(f,'loop');
  if(l0===0)return 'noLoop';
  const l=P.get(l0),fa=P.get(word(l,'face'));
  if(l?.type!==15||fa?.type!==14)return 'unreadableLoopFace';
  const found=new Set();
  for(const slot of ['shell','front_shell']){
   const id=word(fa,slot);
   if(!id)continue;
   const sh=P.get(id);if(sh?.type!==13)return 'unreadableShell';
   const direct=word(sh,'body');if(direct){if(P.get(direct)?.type!==12)return 'untypedShellBody';found.add(direct);}
   const rid=word(sh,'region');if(rid){
    const r=P.get(rid),rbody=word(r,'body');
    if(r?.type!==19||P.get(rbody)?.type!==12)return 'untypedRegionBody';
    found.add(rbody);
   }
  }
  return found.size===1&&found.has(body)?'sameBodyLoop':found.size?'differentBodyLoop':'unboundBodyLoop';
 }
 const local={},candidate=[],examples=[];
 function check(l){
  const lit=chr(l,'sense'),s=field(l,'sense');
  if(lit!=='+'&&lit!=='-')return {status:lit===undefined?'senseAbsent':'otherLiteralSense'};
  const owner=word(l,'owner'),os=field(l,'owner'),prior=oldOwner.get(os.start);
  assert(prior&&prior[1]===os.end&&prior[3]===1714&&prior[4]==='plain');
  oldOwner.delete(os.start);
  const relation=prior[2].split('.').at(-1);
  bump(counts,'owner.'+relation);bump(counts,lit==='+'?'literalPlus':'literalMinus');
  if(relation!=='primaryEdge'){
   assert(P.get(owner)?.type===12&&['bodyHead','bodyLocal'].includes(relation));
   return {status:'nonPrimaryBodyCarrier'};
  }
  const e=P.get(owner),body=edges.get(owner);
  if(e?.type!==16||!body||word(e,'curve')!==l.index)return {status:'unverifiedPrimaryEdgeBody'};
  if(primary.get(l.index)!==1)return {status:'multiplePrimaryEdges'};
  const f=P.get(word(e,'fin')),p=P.get(word(f,'other'));
  if(f?.type!==17||p?.type!==17||f.index===p.index||word(p,'other')!==f.index||word(f,'edge')!==e.index||word(p,'edge')!==e.index)return {status:'missingOrNonreciprocalFINPair'};
  const sf=chr(f,'sense'),sp=chr(p,'sense');
  if(!(sf==='+'&&sp==='-'||sf==='-'&&sp==='+'))return {status:'nonoppositeFINSenses'};
  const f0=sf==='-'?f:p,f1=sf==='+'?f:p;
  const c=[word(f0,'curve'),word(f1,'curve')];
  if(c.some(x=>x===undefined||x&&x!==l.index))return {status:'otherOrAbsentFINCarrier'};
  if(c.some(Boolean))bump(counts,'explicitSameFINCarrier');
  const bodyChecks=[finBody(f0,body),finBody(f1,body)];
  if(bodyChecks.some(x=>!['noLoop','sameBodyLoop'].includes(x)))return {status:'FINLoop.'+bodyChecks.find(x=>!['noLoop','sameBodyLoop'].includes(x))};
  const v0=P.get(word(f0,'vertex')),v1=P.get(word(f1,'vertex'));
  if(v0?.type!==18||v1?.type!==18)return {status:'missingTypedFINVertex'};
  if(v0.index===v1.index)return {status:'sameFINVertex'};
  if(vertices.get(v0.index)!==body||vertices.get(v1.index)!==body)return {status:'vertexNotOnSameBodyRoster'};
  const p0=P.get(word(v0,'point')),p1=P.get(word(v1,'point'));
  if(p0?.type!==29||p1?.type!==29||p0.index===p1.index||word(p0,'owner')!==v0.index||word(p1,'owner')!==v1.index)
    return {status:'pointMissingOrOwnershipUnproved'};
  const x=vec(p0,'pvec'),y=vec(p1,'pvec'),v=vec(l,'direction'),origin=vec(l,'pvec');
  if(!x||!y||!v||!origin)return {status:'nonfiniteOrUnvalidatedVector'};
  const chord=minus(y,x);
  if(allZero(chord))return {status:'zeroChord'};
  if(allZero(v))return {status:'zeroDirection'};
  const q=dot(v,chord);
  if(q===0n)return {status:'zeroDot'};
  const parallel=allZero(cross(v,chord)),on=parallel&&allZero(cross(v,minus(x,origin)));
  if(parallel)bump(counts,'exactParallelChord');
  if(on)bump(counts,'exactBothVerticesOnStoredLine');
  if(bodyChecks.every(x=>x==='sameBodyLoop'))bump(counts,'dotWitnessTwoSameBodyLoops');
  else bump(counts,'dotWitnessIncludesLooplessFIN');
  const agrees=(q>0n)===(lit==='+');
  bump(shifts,'reversedChordTests');if((-q>0n)===(lit==='+'))bump(shifts,'reversedChordAgreements');
  for(const d of [-4,-2,2,4]){
   bump(shifts,'typeIndexSenseShiftTests');
   const a=idx.get(l.index),z=ptr(a.start+d);
   if(l.start+d>=0&&l.start+d+2<=b.length&&b.readInt16BE(l.start+d)===30&&z?.[0]===l.index&&b[s.start+d]===b[s.start])
    bump(shifts,'typeIndexSenseShiftMatches');
  }
  return {status:agrees?'matchesOrderedFINChord':'contradictsOrderedFINChord',parallel,on,edge:e.index};
 }
 for(const l of g.nodes){
  if(l.type!==30)continue;
  const result=check(l),s=field(l,'sense');
  const k=result.status;bump(counts,k);bump(local,k);
  if(!['senseAbsent','otherLiteralSense'].includes(k)){
   const role=k==='matchesOrderedFINChord'?'corroboratedByOrderedFINChord':'literalNamedSense';
   candidate.push([s.start,s.end,'localLineSense.LINE.sense.'+role]);
   if(k!=='matchesOrderedFINChord'&&k!=='nonPrimaryBodyCarrier'&&examples.length<4)
    examples.push([s.start,s.end,k,result.edge??null,result.parallel??null,result.on??null]);
  }
 }
 assert(!oldOwner.size);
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
          overlayBytes:overlays.reduce((n,s)=>n+s[1]-s[0],0),local,examples};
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
assert(prior===1850724);
if(!streamRanges)console.log(JSON.stringify({counts,shifts,earlierResidual:prior,
    coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
