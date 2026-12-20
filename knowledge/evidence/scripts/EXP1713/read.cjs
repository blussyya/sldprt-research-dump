'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC,PRIOR]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const targets=new Map(),frames=[],counts={};
const key=(h,i,j)=>h+':'+i+':'+j;
const known=new Map(JSON.parse(fs.readFileSync(PRIOR)).frames.map(r=>[key(r.h,r.stream,r.frame),r]));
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

function inspect(xt,g,t,frame){
 const N=new Map(g.nodes.map(n=>[n.index,n]));
 const SP=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const analytic=new Set(['PLANE','CONE','CYLINDER','SPHERE','TORUS']);
 function words(n,key){
   const s=SP.get(n.index+':'+n.name+'.'+key);
   assert(s&&s.start>=n.start&&s.end<=n.end&&(s.end-s.start)%8===0);
   const w=Array.isArray(s.value)?s.value:[s.value];
   assert((s.end-s.start)===w.length*8);
   const raw=w.map((q,i)=>{
     const m=s.start+8*i,f=xt.readDoubleBE(m);
     assert(q===null?f===-3.14158e13:Object.is(q,f));
     return xt.subarray(m,m+8).toString('hex');
   });
   return {at:s.start,end:s.end,words:raw};
 }
 const all=new Map();
 const rows=[];
 for(const e of g.nodes){
   if(e.name!=='EDGE')continue;
   const c=N.get(e.values.curve);
   if(c?.name!=='CIRCLE')continue;
   const p=N.get(e.values.fin),m=N.get(p?.values.other);
   const B=N.get(e.values.owner);
   const bounded={edge:e.index,edgeId:e.values.node_id,circle:c.index,circleId:c.values.node_id,body:B?.index??null,bodyKind:B?.values.body_type??null};
   const fail=why=>all.set(why,(all.get(why)??0)+1);
   if(c.values.owner!==e.index||B?.name!=='BODY'){
     fail('unbound circle or BODY');continue;
   }
   if(!(p?.name==='FIN'&&m?.name==='FIN'&&p.values.edge===e.index&&m.values.edge===e.index&&
    p.values.sense==='+'&&m.values.sense==='-'&&m.values.other===p.index)){
      fail('unbound reciprocal FIN');continue;
   }
   if(p.values.vertex||m.values.vertex){
      fail('stored vertex pointer');continue;
   }
   if(p.values.curve||m.values.curve){
      fail('alternate FIN curve');continue;
   }
   const contexts=[p,m].map(f=>{
      const l=N.get(f.values.loop);
      const F=N.get(l?.values.face),S=N.get(F?.values.surface);
      if(l?.name!=='LOOP'||l.values.fin!==f.index||f.values.forward!==f.index||f.values.backward!==f.index||
        F?.name!=='FACE'||![F.values.shell,F.values.front_shell].some(s=>N.get(s)?.values.body===B.index))return null;
      return {f,l,F,S};
   });
   if(contexts.some(x=>!x)||contexts[0].F===contexts[1].F){
      fail('not two separate owned one-FIN loops');continue;
   }
   if(contexts.some(x=>!analytic.has(x.S?.name))){
      fail('nonanalytic owned support pair');continue;
   }
   const geom=(n,ks)=>Object.fromEntries(ks.map(k=>[k,words(n,k)]));
   const ss=contexts.map(({f,l,F,S})=>{
     const keys=S.name==='PLANE'?['pvec','normal','x_axis']:S.name==='CYLINDER'?['pvec','axis','x_axis','radius']:
       S.name==='CONE'?['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle']:
       S.name==='SPHERE'?['centre','axis','x_axis','radius']:['centre','axis','x_axis','major_radius','minor_radius'];
     return {kind:S.name,face:F.index,faceId:F.values.node_id,loop:l.index,fin:f.index,surface:S.index,
       sense:[f.values.sense,F.values.sense,S.values.sense],fields:geom(S,keys)};
   });
   rows.push({...bounded,status:'exact input bound',circleSense:c.values.sense,fields:geom(c,['centre','normal','x_axis','radius']),supports:ss});
 }
 return {counts:Object.fromEntries(all),rows};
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
    const expected=known.get(key(h,t.stream,t.frame));
    assert(expected?.expandedDigest===proof.expandedDigest&&expected?.streamDigest===proof.streamDigest);
    const data=inspect(xt,g,t,proof);
    frames.push({...proof,data});
  }
}
assert(targets.size===0&&counts.verifiedFrames===289);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
console.log(JSON.stringify(frames));
