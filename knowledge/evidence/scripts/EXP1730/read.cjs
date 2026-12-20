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

function inspect(xt,g,t,proof){
 const nodes=new Map(g.nodes.map(n=>[n.index,n])),data=g.nodes.filter(n=>n.name==='INTERSECTION_DATA'),
    cs=g.nodes.filter(n=>n.type===38),charts=g.nodes.filter(n=>n.type===40);
 if(!data.length&&!charts.length)return null;
 const meta={pointers:cs[0]?.pointers,schema:g.edits.filter(x=>[38,40,41,204].includes(x.type)),
             near:data.slice(0,3).map(n=>g.nodes.slice(g.nodes.indexOf(n)-4,g.nodes.indexOf(n)+3).map(k=>[k.index,k.name,k.length]))};
 const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const words=(a,z)=>xt.subarray(a,z).toString('hex');
 const span=(n,label)=>{const s=spans.get(n.index+':'+label);
   if(!s)return null;
   return {at:s.start,end:s.end,count:n.length,word:words(s.start,s.end)};
 };
 const refs=new Map();
 for(const n of g.nodes)for(const p of n.pointers){
   if(!refs.has(p.target))refs.set(p.target,[]);
   refs.get(p.target).push([n.name,n.index,p.field]);
 }
 const C=cs.map(n=>{
   const q=n.values;
   const v=nodes.get(q.chart);
   const e=nodes.get(q.owner),f=nodes.get(e?.values.fin),m=nodes.get(f?.values.other);
   let endpoint=null;
   if(e?.name==='EDGE'&&e.values.curve===n.index&&nodes.get(e.values.owner)?.name==='BODY'
      &&f?.name==='FIN'&&m?.name==='FIN'&&f.index!==m.index&&f.values.sense==='+'&&m.values.sense==='-'
      &&f.values.edge===e.index&&m.values.edge===e.index&&m.values.other===f.index
      &&!f.values.curve&&!m.values.curve){
       const refs=[m,f].map(y=>{
          const vertex=nodes.get(y.values.vertex),pt=nodes.get(vertex?.values.point);
          if(vertex?.name!=='VERTEX'||vertex.values.owner!==e.values.owner
             ||pt?.name!=='POINT'||pt.values.owner!==vertex.index)return null;
          const xyz=span(pt,'POINT.pvec');
          assert(xyz&&xyz.end-xyz.at===24);
          assert(pt.values.pvec.every((word,j)=>Object.is(word,xt.readDoubleBE(xyz.at+8*j))));
          return [y.index,vertex.index,pt.index,xyz];
       });
       if(refs[0]&&refs[1]&&refs[0][1]!==refs[1][1]&&refs[0][3].word!==refs[1][3].word)
          endpoint={edge:e.index,owner:e.values.owner,edgeSense:e.values.sense??null,refs};
   }
   return {index:n.index,pointers:n.pointers,sense:q.sense,endpoint,
      chart:v?.name==='CHART'?{index:v.index,chartCount:v.values.chart_count,n:v.length,parsedXYZMatches:v.values.hvec.every((a,j)=>a.length===3&&a.every((w,k)=>Object.is(w,xt.readDoubleBE(spans.get(v.index+':CHART.hvec').start+24*j+8*k)))),position:span(v,'CHART.hvec')}:null,
      limits:[q.start,q.end].map(i=>{const p=nodes.get(i);return p?.name==='LIMIT'?{index:i,type:p.values.type,n:p.length,position:span(p,'LIMIT.hvec')}:null;}),
      surfaces:q.surface?.map(i=>{const p=nodes.get(i);const raw={};
           if(['PLANE','CYLINDER','CONE'].includes(p?.name)){
              for(const key of ['pvec',p.name==='PLANE'?'normal':'axis','x_axis']){
                 const range=spans.get(p.index+':'+p.name+'.'+key);
                 assert(range&&range.end-range.start===24);
                 assert(p.values[key].every((v,j)=>Object.is(v,xt.readDoubleBE(range.start+j*8))));
                 raw[key]={at:range.start,end:range.end};
              }
           }
           return {index:i,kind:p?.name,values:p?.values,raw};})};
 });
 return {meta,C,data:data.map(n=>({index:n.index,refs:refs.get(n.index)??[],type:n.values.uv_type,typeSpan:span(n,'INTERSECTION_DATA.uv_type'),values:span(n,'INTERSECTION_DATA.values')})),
 charts:charts.map(n=>[n.index,refs.get(n.index)??[]])};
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
