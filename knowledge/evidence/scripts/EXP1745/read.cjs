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

function inspect(b,g,t,frame){
 const P=new Map(g.nodes.map(n=>[n.index,n])),all=g.nodes.filter(n=>n.type===38);
 if(!all.length)return null;
 const bySpans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const is=g.spans.filter(s=>s.label==='node_index');
 const idx=new Map(g.nodes.map((n,i)=>[n.index,is[i]]));
 const schema=new Map(g.edits.map(e=>[e.type,e.fields]));
 assert(is.length===g.nodes.length);
 const fields={};
 const span=(n,k)=>n&&bySpans.get(n.index+':'+n.name+'.'+k);
 function ptr(p){
  if(p<0||p+2>b.length)return null;
  const q=b.readInt16BE(p);if(q>0)return [q-1,2];
  if(!q||p+4>b.length)return null;
  const hi=b.readInt16BE(p+2);return hi>0?[hi*32767-q-1,4]:null;
 }
 const c=new Set();
 function node(n){
  if(c.has(n.index))return;
  const a=idx.get(n.index),q=ptr(a.start);
  assert(q&&q[0]===n.index&&q[1]===a.end-a.start&&a.value===n.index&&b.readInt16BE(n.start)===n.type);
  if(n.length!==null)assert(n.length===b.readInt32BE(a.start-4));
  c.add(n.index);
 }
 function refs(n,k){
  node(n);
  const a=span(n,k);assert(a&&a.kind==='p');
  const x=Array.isArray(a.value)?a.value:[a.value];
  let p=a.start;
  for(const v of x){
   const l=ptr(p);assert(l&&l[0]===v);p+=l[1];
  }
  assert(p===a.end&&JSON.stringify(a.value)===JSON.stringify(n.values[k]));
  return x;
 }
 const ref=(n,k)=>P.get(refs(n,k)[0]);
 function numeric(n,k,kind){
  const s=span(n,k);
  node(n);assert(s&&s.kind===kind);
  const v=Array.isArray(s.value)?s.value:[s.value],width={d:4,n:2,l:1,u:1}[kind];
  assert(s.end-s.start===v.length*width);
  for(const [i,x] of v.entries()){
   const p=s.start+i*width,q=width===1?b[p]:width===2?b.readInt16BE(p):b.readInt32BE(p);
   assert(kind==='l'?(q===0||q===1)&&Boolean(q)===x:q===x);
  }
  return s.value;
 }
 function rawF64(n,k,kind){
  const s=span(n,k);node(n);assert(s&&s.kind===kind);
  const values=s.value.flat();assert(s.end-s.start===values.length*8);
  for(const [i,x] of values.entries()){
   const p=s.start+i*8,v=b.readDoubleBE(p),bits=b.readBigUInt64BE(p);
   assert(Object.is(bits===0xc2bc928f996e0000n?null:v,x));
  }
  return [s.start,s.end,b.subarray(s.start,s.end).toString('hex')];
 }
 const shapes=new Map();
 function shape(s){
  if(shapes.has(s.index))return;
  const n=ref(s,'nurbs'),d=ref(s,'data');
  if(n?.type!==126||d?.type!==125){shapes.set(s.index,{refused:'untypedSURFACE_DATAorNURBS'});return;}
  const vs=ref(n,'bspline_vertices'),rational=numeric(n,'rational','l'),dim=numeric(n,'vertex_dim','n');
  if(vs?.type!==45||dim!==(rational?4:3)){shapes.set(s.index,{refused:'controlTypeOrDimension'});return;}
  const controls=rawF64(vs,'vertices','f');
  const out={n:n.index,data:d.index,controlsId:vs.index,controls,dim,rational,axis:[]};
  for(const a of ['u','v']){
   const periodic=numeric(n,a+'_periodic','l'),degree=numeric(n,a+'_degree','n'),nVerts=numeric(n,'n_'+a+'_vertices','d'),nKnots=numeric(n,'n_'+a+'_knots','d');
   const knot=ref(n,a+'_knots'),mult=ref(n,a+'_knot_mult');
   if(knot?.type!==128||mult?.type!==127){shapes.set(s.index,{refused:'knotOrMultiplicityType'});return;}
   const knots=rawF64(knot,'knots','f'),mults=numeric(mult,'mult','n');
   const original=rawF64(d,'original_'+a+'int','i'),extended=rawF64(d,'extended_'+a+'int','i');
   out.axis.push({periodic,degree,nVerts,nKnots,knots,mults,original,extended});
  }
  shapes.set(s.index,out);
 }
 const curves=[];
 for(const n of all){
  const support=refs(n,'surface').map(id=>P.get(id)),h=ref(n,'chart'),a=ref(n,'intersection_data');
  assert(support.length===2&&support.every(Boolean)&&h?.type===40&&a?.name==='INTERSECTION_DATA');
  const kind=numeric(a,'uv_type','u'),count=numeric(h,'chart_count','d');
  assert(count===h.length);
  const chart=rawF64(h,'hvec','h'),data=rawF64(a,'values','f');
  for(const s of support)if(s.type===124)shape(s);
  const companions=data[2],a0=data[0],a1=data[1];
  const controls={};
  for(const d of [-4,-2,2,4])if(a0+d>=a.start&&a1+d<=a.end)controls[d]=b.subarray(a0+d,a1+d).toString('hex');
  curves.push({id:n.index,chartId:h.index,dataId:a.index,support:support.map(s=>[s.index,s.name]),
               kind,count,chart,data,controls});
 }
 return {curves,shapes:[...shapes]};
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
    if(data)frames.push({...proof,...data});
  }
}
assert(targets.size===0&&counts.verifiedFrames===289);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
console.log(JSON.stringify(frames));
