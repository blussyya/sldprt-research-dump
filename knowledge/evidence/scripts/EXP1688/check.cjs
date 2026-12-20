'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const argv=process.argv.slice(2);
const streamRanges=argv.at(-1)==='--ranges';
if(streamRanges)argv.pop();
const [R,S,ROOT,SC,...referenceArgs]=argv.map(x=>path.resolve(x));
assert(referenceArgs.length===6);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],counts={rawParserGapBytes:0,rawParserGaps:0},families=new Map(),byVersion=new Map();
const byClass={parsedPayload:0,parsedSyntax:0,unframedByParser:0},gapIntervals=[];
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
const refs=['geometry','topology','syntax'].map((name,i)=>probe(referenceArgs[2*i],referenceArgs[2*i+1],name));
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
function inspect(b,g,r,frame){
 assert.equal(g.header.schema,r.schema);
 const n=r.bytes,masks=[];
 for(const [a,z,label] of r.labels)if(label!=='plain')masks.push([a,z,'static']);
 const frameCoverage={};
 for(const ref of refs){
  const [old,offsets]=ref.read(r.h,r.stream,r.frame);
  assert(old.expandedDigest===frame.expandedDigest&&old.streamDigest===frame.streamDigest&&old.bytes===n&&old.code===r.code);
  assert.deepEqual(old.offsets,frame.offsets);
  const width=offsets.reduce((a,v)=>a+v[1]-v[0],0);
  assert.equal(width,old.take);
  frameCoverage[ref.label]=width;
  for(const [a,z] of offsets)masks.push([a,z,ref.label]);
 }
 masks.sort((a,b)=>a[0]-b[0]);
 assert(masks.every(([a,z],i)=>a>=0&&a<z&&z<=n&&(!i||masks[i-1][1]<=a)));
 for(const [a,z,l] of masks)bump(counts,'covered:'+l,z-a);
 const own=new Map(g.nodes.map(x=>[x.index,x]));
 const seenFamilies=new Set();
 let covered=0,left=0,p=0, mask=0;
 const frameCategories={},frameFieldBytes={},remainingRanges=[];
 const ver=byVersion.get(r.code)??{frames:0,total:0,classes:{},fields:{}};
 ver.frames++;ver.total+=n;byVersion.set(r.code,ver);
 function record(a,z,span){
  if(a===z)return;
  assert(a<z&&a>=0&&z<=n);
  if(!span){bump(counts,'rawParserGapBytes',z-a);bump(counts,'rawParserGaps');}
  while(mask<masks.length&&masks[mask][1]<=a)mask++;
  let j=mask,at=a,num=0;
  const fragments=[];
  for(;j<masks.length&&masks[j][0]<z;j++){
   const [u,v]=masks[j],x=Math.max(at,u),y=Math.min(z,v);
   if(at<x)fragments.push([at,x]);
   if(x<y){num+=y-x;at=y;}
  }
  if(at<z)fragments.push([at,z]);
  assert(num+fragments.reduce((a,x)=>a+x[1]-x[0],0)===z-a);
  covered+=num;
  if(!fragments.length)return;
  const node=span?.node?own.get(span.node):null;
  if(span?.node)assert(node&&span.label.startsWith(node.name+'.')&&a>=node.start&&z<=node.end);
  const category=node?'parsedPayload':span?'parsedSyntax':'unframedByParser';
  const label=span?.label??'gap',kind=span?.kind??null,type=node?.type??null;
  const k=JSON.stringify([category,type,label,kind]);
  const f=families.get(k)??{category,type,label,kind,remainingBytes:0,remainingSpans:0,fullSpans:0,fragments:0,
                            frames:0,parts:new Set(),byCode:{},maxFragment:0,largestWitness:null};
  families.set(k,f);
  f.parts.add(r.h);
  if(!seenFamilies.has(k)){seenFamilies.add(k);f.frames++;}
  f.remainingSpans++;f.fragments+=fragments.length;
  if(!num)f.fullSpans++;
  const cv=f.byCode[r.code]??{bytes:0,spans:0,frames:0};f.byCode[r.code]=cv;
  cv.spans++;
  if(!frameFieldBytes[k])cv.frames++;
  for(const [x,y] of fragments){
   const b=y-x;
   remainingRanges.push([x,y,label,kind]);
   left+=b;f.remainingBytes+=b;cv.bytes+=b;
   bump(byClass,category,b);bump(frameCategories,category,b);
   bump(frameFieldBytes,k,b);bump(ver.fields,k,b);bump(ver.classes,category,b);
   if(b>f.maxFragment){f.maxFragment=b;f.largestWitness=[r.h,r.stream,r.frame,x,y,node?.index??null];}
   if(category==='unframedByParser')gapIntervals.push([r.h,r.stream,r.frame,x,y]);
  }
 }
 for(const span of g.spans){
  if(span.start===span.end)continue;
  assert(span.start>=p&&span.end<=n);
  if(p<span.start)record(p,span.start,null);
  record(span.start,span.end,span);p=span.end;
 }
 if(p<n)record(p,n,null);
 assert(left+covered===n&&covered===masks.reduce((s,x)=>s+x[1]-x[0],0));
 bump(counts,'remaining',left);
 assert(remainingRanges.every((s,j)=>!j||remainingRanges[j-1][1]<=s[0]));
 const row=JSON.stringify([r.h,r.stream,r.frame,remainingRanges]);
 if(streamRanges)console.log(row);
 return {frameCoverage,coarseLeft:left,frameCategories,residualSpans:remainingRanges.length,
         residualDigest:sha(Buffer.from(row))};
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
    frames.push({...proof,...census});
  }
}
assert(targets.size===0&&frames.length===289);
for(const ref of refs)ref.finish();
const ordered=[...families.values()].map(f=>({...f,parts:f.parts.size})).sort((a,b)=>b.remainingBytes-a.remainingBytes||
 a.label.localeCompare(b.label)||(a.type??0)-(b.type??0)||String(a.kind).localeCompare(String(b.kind)));
assert(ordered.reduce((a,x)=>a+x.remainingBytes,0)===counts.remaining&&counts.remaining===7228055);
assert(Object.values(byClass).reduce((a,x)=>a+x,0)===counts.remaining);
for(const f of ordered){
 const v=Object.values(f.byCode);
 assert(v.reduce((s,x)=>s+x.bytes,0)===f.remainingBytes&&v.reduce((s,x)=>s+x.spans,0)===f.remainingSpans&&
        v.reduce((s,x)=>s+x.frames,0)===f.frames);
}
assert([...byVersion.values()].reduce((s,v)=>s+Object.values(v.classes).reduce((x,y)=>x+y,0),0)===counts.remaining);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
const index=createHash('sha256');
for(const f of frames)index.update(f.residualDigest+'\n');
if(!streamRanges)console.log(JSON.stringify({counts,byClass,orderedResidualDigest:index.digest('hex'),byVersion:[...byVersion].sort((a,b)=>a[0]-b[0]),families:ordered,gapIntervals,frames}));
