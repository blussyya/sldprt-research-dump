'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===37);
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
refs.push(probe(referenceArgs[31],referenceArgs[32],'lineSense'));
refs.push(probe(referenceArgs[33],referenceArgs[34],'faceSense'));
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
const targetFields={12:[],16:['owner','fin','curve'],17:['edge','other','sense','vertex','curve'],18:['owner','point'],29:['owner','pvec'],
38:['owner','chart','start','end','intersection_data'],40:['chart_count','hvec'],41:['type','hvec']};
const priorCharts=JSON.parse(fs.readFileSync(referenceArgs[14])).frames;
const limitByFrame=new Map(priorCharts.map(f=>[key(f.h,f.stream,f.frame),f]));
const E1720=new Map(JSON.parse(fs.readFileSync(referenceArgs[35])).rows.map(q=>[q.key.slice(0,4).join(':'),q]));
const E1730=new Map();
for(const q of JSON.parse(fs.readFileSync(referenceArgs[36])).verified){
 const k=q.slice(0,4).join(':');
 E1730.set(k,[...(E1730.get(k)??[]),q]);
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
 const P=new Map(g.nodes.map(n=>[n.index,n])),fields=new Map(),indices=g.spans.filter(s=>s.label==='node_index'),schema=new Map(g.edits.map(e=>[e.type,e]));
 const I=new Map(g.nodes.map((n,i)=>[n.index,indices[i]])),next=new Map(g.nodes.map((n,i)=>[n.index,g.nodes[i+1]]));
 assert(indices.length===g.nodes.length);
 for(const s of g.spans){
  if(!s.node)continue;
  const n=P.get(s.node),f=s.label.slice(n.name.length+1);
  if(n.type!==41&&!targetFields[n.type]?.includes(f))continue;
  const row=fields.get(n.index)??new Map();assert(!row.has(f));row.set(f,s);fields.set(n.index,row);
 }
 const field=(n,f)=>n&&fields.get(n.index)?.get(f);
 const local={},tuples=new Map(),defs=new Map(),witnesses=[],uses=new Map();
 function ptr(p){
  if(p<0||p+2>b.length)return null;
  const q=b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=b.readInt16BE(p+2);return hi>0?[hi*32767-q-1,4]:null;
 }
 function rawNode(n){
  const a=I.get(n.index),q=ptr(a.start);
  assert(q&&q[0]===n.index&&q[1]===a.end-a.start&&a.value===n.index&&b.readInt16BE(n.start)===n.type);
  return a;
 }
 function word(n,f){
  const s=field(n,f);if(!s)return undefined;
  const q=ptr(s.start),a=rawNode(n);
  assert(q&&q[0]===s.value&&s.value===n.values[f]&&s.start+q[1]===s.end&&s.kind==='p'&&s.start>=a.end&&s.end<=n.end);
  if(!q[0])assert(q[1]===2&&b.readInt16BE(s.start)===1);
  return q[0];
 }
 function chr(n,f){
  const s=field(n,f);if(!s)return undefined;
  rawNode(n);assert(s.kind==='c'&&s.end-s.start===1&&s.value===n.values[f]&&String.fromCharCode(b[s.start])===s.value);return s.value;
 }
 function xyz(b,a,values){
  assert(values.length===3);
  let finite=true;for(let i=0;i<3;i++){
   const raw=b.readDoubleBE(a+8*i),sentinel=b.readBigUInt64BE(a+8*i)===0xc2bc928f996e0000n;
   assert(Object.is(sentinel?null:raw,values[i]));
   if(!Number.isFinite(raw)||sentinel)finite=false;
  }
  return {at:a,bytes:b.subarray(a,a+24),finite};
 }
 function range(n,f){
  const s=field(n,f),a=rawNode(n);
  assert(s&&s.kind==='h'&&s.end-s.start===24*n.length&&s.start>=a.end&&s.end<=n.end&&s.value.length===n.length);
  return s.value.map((q,i)=>xyz(b,s.start+i*24,q));
 }
 for(const n of g.nodes){
  if(n.type!==41)continue;
  const a=rawNode(n),s=field(n,'type'),f=schema.get(n.type).fields,l=field(n,'hvec'),t=chr(n,'type');
  const seen=defs.size===0,afterTag=seen?schema.get(41).end:n.start+2;
  assert(afterTag+4===a.start&&b.readInt32BE(afterTag)===n.length);
  const lay=fields.get(n.index),typeField=f.find(q=>q.name==='type'),arrayField=f.find(q=>q.name==='hvec');
  assert(lay.size===f.length&&typeField?.kind==='c'&&typeField.count===1&&arrayField?.kind==='h'&&arrayField.count==='*');
  let end=a.end;
  for(const q of f){
   const g=lay.get(q.name);assert(g&&g.kind===q.kind&&g.start===end);end=g.end;
   if(q!==typeField&&q!==arrayField){
    bump(counts,'otherDeclaredLayout.'+q.kind+'.'+(g.end-g.start));
   }
  }
  assert(end===n.end&&['L','H','T','B'].includes(t));
  const v=next.get(n.index);
  assert(v?v.start===end&&b.readInt16BE(end)===v.type:end+4===g.consumed&&b.readUInt32BE(end)===65537);
  const rows=range(n,'hvec');assert(rows.length===n.length);
  defs.set(n.index,{n,t,s,l,rows});
  bump(counts,'limitNodes');bump(counts,'recordShape.'+t+'.'+rows.length);
  bump(local,'recordShape.'+t+'.'+rows.length);
  for(const row of rows){
   if(!row.finite)bump(counts,'nonfiniteOrNullTuple');
   tuples.set(row.at,{row,type:t,j:(row.at-l.start)/24,hits:[],edges:[]});
  }
  for(const d of [-4,-2,2,4]){
   bump(shifts,'framingTrials');
   const q=ptr(a.start+d);
   if(n.start+d>=0&&n.start+d+2<=b.length&&b.readInt16BE(n.start+d)===41&&q?.[0]===n.index&&q[1]===a.end-a.start&&
      afterTag+d>=0&&afterTag+d+4<=b.length&&b.readInt32BE(afterTag+d)===n.length&&b[s.start+d]===b[s.start])
    bump(shifts,'framingTies');
  }
 }
 function endpoints(n){
  const e=P.get(word(n,'owner')),f=P.get(word(e,'fin')),p=P.get(word(f,'other'));
  const body=word(e,'owner');
  if(e?.type!==16||word(e,'curve')!==n.index||P.get(body)?.type!==12||f?.type!==17||p?.type!==17||
     f.index===p.index||word(f,'edge')!==e.index||word(p,'edge')!==e.index||word(p,'other')!==f.index||
     chr(f,'sense')!=='+'||chr(p,'sense')!=='-'||word(f,'curve')!==0||word(p,'curve')!==0)return null;
  const pair=[p,f].map(h=>{
   const v=P.get(word(h,'vertex')),q=P.get(word(v,'point')),s=field(q,'pvec');
   if(v?.type!==18||word(v,'owner')!==body||q?.type!==29||word(q,'owner')!==v.index||!s||s.kind!=='v'||s.end-s.start!==24)return null;
   rawNode(q);
   return {h:h.index,v:v.index,p:q.index,xyz:xyz(b,s.start,s.value)};
  });
  if(pair.some(x=>!x||!x.xyz.finite)||pair[0].v===pair[1].v||pair[0].p===pair[1].p||pair[0].xyz.bytes.equals(pair[1].xyz.bytes))return null;
  return {e:e.index,body,pair};
 }
 const qf=limitByFrame.get(k),qcurves=new Map((qf?.records??[]).map(x=>[x.curve,x]));
 if(qf)assert(qf.expandedDigest===frame.expandedDigest&&qf.streamDigest===frame.streamDigest);
 for(const n of g.nodes){
  if(n.type!==38)continue;
  const q=qcurves.get(n.index);assert(q);qcurves.delete(n.index);
  const p=P.get(word(n,'chart'));
  assert(p?.type===40&&p.index===q.chart&&word(n,'intersection_data')===q.data);
  const chartCount=field(p,'chart_count');
  assert(chartCount.kind==='d'&&chartCount.end-chartCount.start===4&&b.readInt32BE(chartCount.start)===p.length);
  const ch=range(p,'hvec');
  assert(ch.length===q.sampleCount&&ch[0].at===q.positionRange[0]&&ch.at(-1).at+24===q.positionRange[1]);
  const expected=[defs.get(word(n,'start')),defs.get(word(n,'end'))];
  assert(expected.every(Boolean));
  const e=endpoints(n);
  if(e)bump(counts,'edgeEndpointGuards');
  const key3=k+':'+n.index,previous=E1730.get(key3)??[],prev20=E1720.get(key3);
  if(e){
   const witnessed=[];
   for(const [j,x] of e.pair.entries()){
    const rows=ch.flatMap((z,i)=>z.bytes.equals(x.xyz.bytes)?[i]:[]);
    if(rows.length===1&&(rows[0]===0||rows[0]===ch.length-1))witnessed.push([j,rows[0],x]);
   }
   assert(witnessed.length===previous.length);
   for(const [j,i,x] of witnessed){
    const old=previous.find(a=>a[7]===x.h&&a[8]===x.v&&a[9]===x.p);
    assert(old&&old[4]===p.index&&old[5]===e.e&&old[6]===e.body&&old[10]===i&&old[11]===ch[i].at&&old[12]===ch[i].at+24&&
     old.at(-2)===frame.streamDigest&&old.at(-1)===frame.expandedDigest);
    bump(counts,'replayedEXP1730EdgeRows');
   }
  }else assert(!previous.length);
  if(previous.length)E1730.delete(key3);
  if(prev20){
   assert(prev20.frameDigest===frame.expandedDigest&&prev20.limitIDs.every((x,i)=>x===expected[i].n.index));
   assert(expected.every((x,i)=>x.t==='L'&&x.rows.length===1&&x.rows[0].bytes.equals(ch[i].bytes)));
   assert(prev20.literalEndpointTestsBySlope.every(k=>k.every(x=>!x)));
   bump(counts,'replayedEXP1720Curves');E1720.delete(key3);
  }
  const physical=[];
  for(const [slot,d] of expected.entries()){
   uses.set(d.n.index,(uses.get(d.n.index)??0)+1);
   const wSlot=slot===0?0:ch.length-1,other=slot===0?ch.length-1:0;
   for(const [j,t] of d.rows.entries()){
    const t0=tuples.get(t.at);
    const hit=ch.flatMap((x,i)=>x.bytes.equals(t.bytes)?[i]:[]);
    const ref=[slot,d.n.index,d.t,j,hit];
    assert(q.limitWitnesses.some(x=>JSON.stringify(x)===JSON.stringify(ref)));
    bump(counts,'limitTupleReferences');
    if(!hit.length)bump(counts,'chartNoMatch');
    else if(hit.length!==1)bump(counts,'chartAmbiguousRows');
    else if(hit[0]===wSlot)bump(counts,'chartOrderedOuterMatch');
    else if(hit[0]===other)bump(counts,'chartOppositeOuterMatch');
    else bump(counts,'chartInteriorOnlyMatch');
    if(t.finite&&hit.length===1&&(hit[0]===wSlot||hit[0]===other)){
     t0.hits.push([n.index,slot,hit[0],hit[0]===wSlot]);
     for(const d0 of [-4,-2,2,4]){
      const at=ch[hit[0]].at+d0;
      if(at>=q.positionRange[0]&&at+24<=q.positionRange[1]){
       bump(shifts,'chartXYZDisplacedTrials');
       if(b.subarray(at,at+24).equals(t.bytes))bump(shifts,'chartXYZDisplacedTies');
      }
     }
    }
    if(e&&t.finite)for(const [vi,x] of e.pair.entries())if(t.bytes.equals(x.xyz.bytes)){
     t0.edges.push([n.index,slot,vi]);bump(counts,vi===slot?'orderedFINLimitMatch':'oppositeFINLimitMatch');
     if(hit.length===1&&(hit[0]===0||hit[0]===ch.length-1))bump(counts,'bothWitnessKindsForTupleUse');
     else bump(counts,'FINWithoutUniqueOuterChartMatch');
    }
    physical.push(ref);
   }
  }
  assert(physical.length===q.limitWitnesses.length);
 }
 assert(!qcurves.size);
 limitByFrame.delete(k);
 for(const [id,n] of defs){
  const u=uses.get(id)??0;
  bump(counts,'physicalLimitReferenceCount.'+u);
 }
 const candidate=[];
 for(const [a,x] of [...tuples].sort((a,b)=>a[0]-b[0])){
  const role=x.hits.length&&x.edges.length?'exactOuterChartAndOwnedFINXYZCopy':x.hits.length?'exactOuterChartXYZCopy':x.edges.length?'exactOwnedFINXYZCopy':'declaredTripletNoUniqueXYZWitness';
  bump(counts,'physicalTupleRole.'+role);bump(counts,'typeTupleRole.'+x.type+'.'+x.j+'.'+role);
  bump(local,role);
  candidate.push([a,a+24,'localLimitTuple.LIMIT.hvec.'+x.type+'.'+role]);
  if(x.hits.length||x.edges.length)witnesses.push([a,x.hits,x.edges]);
 }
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
          overlayBytes:overlays.reduce((n,s)=>n+s[1]-s[0],0),local,witnesses};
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
assert(prior===1818122&&!limitByFrame.size&&!E1720.size&&!E1730.size);
if(!streamRanges)console.log(JSON.stringify({counts,shifts,earlierResidual:prior,
    coarseAfter:prior-counts.newBytes,orderedAssignmentDigest:index.digest('hex'),frames}));
