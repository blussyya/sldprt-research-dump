'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===23);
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
const FIELDS={13:['face','front_face'],14:['attributes_groups','shell','surface','next','previous','front_shell','next_front','previous_front','next_on_surface','previous_on_surface','sense'],15:['attributes_groups','face','next','fin']};
const SURF=new Set([50,51,52,53,54,56,59,60,67,68,124]);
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
 const P=new Map(g.nodes.map(n=>[n.index,n])),schema=new Map(g.edits.map(e=>[e.type,e.fields])),byField=new Map(),indices=g.spans.filter(s=>s.label==='node_index');
 assert(indices.length===g.nodes.length);
 const idx=new Map(g.nodes.map((n,i)=>[n.index,indices[i]]));
 const field=(n,f)=>n&&byField.get(n.index)?.get(f);
 for(const s of g.spans){
  if(!s.node)continue;
  const n=P.get(s.node),key=s.label.slice(n.name.length+1);
  if(!(FIELDS[n.type]?.includes(key)||n.type===81&&['owner','previous','next'].includes(key)||SURF.has(n.type)&&['owner','geometric_owner'].includes(key)))continue;
  const m=byField.get(n.index)??new Map();assert(!m.has(key));m.set(key,s);byField.set(n.index,m);
 }
 function ptr(p){
  if(p<0||p+2>b.length)return null;
  const q=b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=b.readInt16BE(p+2);return hi>0?[hi*32767-q-1,4]:null;
 }
 const verified=new Set();
 function confirm(n){
  if(verified.has(n.index))return;
  const a=idx.get(n.index),q=ptr(a.start);
  assert(q&&q[0]===n.index&&a.start+q[1]===a.end&&a.value===n.index&&b.readInt16BE(n.start)===n.type);
  verified.add(n.index);
 }
 function word(n,f){
  const s=field(n,f); if(!s)return null;
  const q=ptr(s.start);
  assert(q&&q[0]===s.value&&s.value===n.values[f]&&s.start+q[1]===s.end&&s.kind==='p'&&s.start>=idx.get(n.index).end&&s.end<=n.end);
  if(!q[0])assert(q[1]===2&&b.readInt16BE(s.start)===1);
  confirm(n);return {s,id:q[0],width:q[1]};
 }
 const local={},candidate=new Map(),use=(n,f,k)=>{
  const w=word(n,f);assert(w);
  const label=n.name+'.'+f+'.'+k,x=[w.s.start,w.s.end,'localLoopFace.'+label,label];
  const old=candidate.get(w.s.start);if(old){assert.deepEqual(old,x);return;}
  candidate.set(w.s.start,x);
  bump(counts,label);bump(local,label);
  for(const d of [-4,-2,2,4]){
   bump(shifts,'jointTrials');
   const a=idx.get(n.index),q=ptr(a.start+d),e=ptr(w.s.start+d);
   if(n.start+d>=0&&n.start+d+2<=b.length&&b.readInt16BE(n.start+d)===n.type&&q?.[0]===n.index&&e?.[0]===w.id&&e[1]===w.width)bump(shifts,'jointMatches');
   if(w.s.start+d>=a.end&&w.s.end+d<=n.end){
    bump(shifts,w.id?'nonNullFieldTrials':'nullFieldTrials');
    if(e?.[0]===w.id&&e[1]===w.width)bump(shifts,w.id?'nonNullFieldMatches':'nullFieldMatches');
   }
  }
 };
 const get=(n,f)=>word(n,f)?.id;
 const rosters={shell:new Set(),front_shell:new Set()};
 for(const n of g.nodes){
  if(n.type!==13)continue;
  for(const [root,own,next,prev] of [['face','shell','next','previous'],['front_face','front_shell','next_front','previous_front']]){
   const h=get(n,root);
   if(h===undefined){bump(counts,'SHELL.'+root+'.absent');continue;}
   if(!h){use(n,root,'literalNull');continue;}
   const seen=new Set(),members=[];let cur=h,back=0,failed=false;
   while(cur){
    const f=P.get(cur);
    if(f?.type!==14||seen.has(cur)||get(f,own)!==n.index||get(f,prev)!==back){failed=true;break;}
    seen.add(cur);members.push(f);back=cur;cur=get(f,next);
    if(cur===undefined){failed=true;break;}
   }
   if(failed){
    bump(counts,'SHELL.'+root+'.unprovedRoster');continue;
   }
   use(n,root,'checkedFaceRosterRoot');
   for(const f of members){
    rosters[own].add(f.index);
    use(f,own,'reciprocalShellRoster');if(get(f,next))use(f,next,'reciprocalShellRoster');if(get(f,prev))use(f,prev,'reciprocalShellRoster');
   }
  }
 }
 for(const n of g.nodes){
  if(n.type!==15&&n.type!==14)continue;
  if(n.type===14){
   const back=get(n,'shell'),front=get(n,'front_shell');
   if(back&&front) {
    bump(counts,back===front?'FACE.literalSameNonNullShellPair':'FACE.literalDistinctNonNullShellPair');
    if(rosters.shell.has(n.index)&&rosters.front_shell.has(n.index))
     bump(counts,back===front?'FACE.bothRostersSameShell':'FACE.bothRostersDistinctShells');
   }else bump(counts,'FACE.oneOrBothShellSlotsNullOrAbsent');
  }
  const fields=n.type===15?['attributes_groups','face','next','fin']:FIELDS[14].filter(x=>x!=='sense');
  for(const f of fields){
   const w=word(n,f);
   if(!w){bump(counts,n.name+'.'+f+'.absent');continue;}
   if(!w.id){use(n,f,'literalNull');continue;}
   if(f==='attributes_groups'){
    let cur=w.id,back=0,failed=false;
    const seen=new Set();
    while(cur){
     const a=P.get(cur);
     if(a?.type!==81||seen.has(cur)||get(a,'owner')!==n.index||get(a,'previous')!==back){failed=true;break;}
     seen.add(cur);back=cur;cur=get(a,'next');
     if(cur===undefined){failed=true;break;}
    }
    if(!failed)use(n,f,'checkedOwnedAttributeChain');
    else bump(counts,n.name+'.'+f+'.unprovedOwnerChain');
   }else if(n.type===14&&f==='surface'){
    const p=P.get(w.id);
    if(!p||!SURF.has(p.type)){bump(counts,'FACE.surface.refusedTargetType');continue;}
    confirm(p);
    const given=['owner','geometric_owner'].filter(k=>get(p,k)===n.index);
    let reciprocal=false;
    for(const [link,reverse] of [['next_on_surface','previous_on_surface'],['previous_on_surface','next_on_surface']]){
     const adj=P.get(get(n,link));
     if(adj?.type!==14||adj.index===n.index||get(adj,'surface')!==p.index||get(adj,reverse)!==n.index)continue;
     reciprocal=true;
     use(n,link,'sameSurfaceReciprocalFace');
    }
    use(n,f,given.length?'typedSurfaceWithDirectBacklink':reciprocal?'typedSurfaceWithReciprocalFace':'typedSurfaceReferenceOnly');
    for(const k of given)bump(counts,'FACE.surfaceBacklink.'+k);
   }else if(n.type===14&&['next_on_surface','previous_on_surface'].includes(f)){
    const adj=P.get(w.id),other=f==='next_on_surface'?'previous_on_surface':'next_on_surface';
    const st=P.get(get(n,'surface'));
    if(adj?.type!==14||adj.index===n.index||!SURF.has(st?.type)||get(adj,'surface')!==st.index||get(adj,other)!==n.index){
     bump(counts,'FACE.'+f+'.unprovedSameSurface');continue;
    }
    use(n,f,'sameSurfaceReciprocalFace');
   }else if(n.type===14&&['shell','front_shell'].includes(f)&&!rosters[f].has(n.index)){
    bump(counts,'FACE.'+f+'.notInReciprocalRoster');
   }
  }
 }
 const out=[];let pi=0,ov=0,bytes=0,oldBytes=0;
 for(const [a,z,label,name] of [...candidate.values()].sort((a,b)=>a[0]-b[0])){
  while(r.labels[pi][1]<=a)pi++;
  const [lo,hi,known]=r.labels[pi];
  assert(lo<=a&&z<=hi);
  while(ov<overlays.length&&overlays[ov][1]<=a)ov++;
  if(known!=='plain'||overlays[ov]?.[0]<z){
   if(known==='plain')assert(overlays[ov][0]<=a&&z<=overlays[ov][1]);
   oldBytes+=z-a;bump(counts,name+'.retainedBytes',z-a);continue;
  }
  bytes+=z-a;bump(counts,name+'.newBytes',z-a);
  out.push([a,z,label]);
 }
 const row=JSON.stringify([r.h,r.stream,r.frame,out]);
 assert(out.every(([a,z],i)=>a<z&&(!i||out[i-1][1]<=a)));
 if(streamRanges)console.log(row);
 return {verifiedSpans:candidate.size,take:bytes,spans:out.length,oldBytes,assignmentDigest:sha(Buffer.from(row)),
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
assert(prior===2289590);
if(!streamRanges)console.log(JSON.stringify({counts,shifts,earlierResidual:prior,
    coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
