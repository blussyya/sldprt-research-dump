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
 function words(n,field,size){
    const s=SP.get(n.index+':'+n.name+'.'+field);
    if(!s)return null;
    assert(s.end-s.start===8*size&&s.start>=n.start&&s.end<=n.end);
    const parsed=size===1?[s.value]:s.value;
    assert(parsed.length===size);
    const out=[];
    for(let i=0;i<size;i++){
      const d=xt.readDoubleBE(s.start+8*i),q=parsed[i];
      assert(q===null?d===-3.14158e13:Object.is(d,q));
      out.push(xt.subarray(s.start+8*i,s.start+8*i+8).toString('hex'));
    }
    return {start:s.start,end:s.end,words:out};
 }
 const row=[];
 for(const e of g.nodes){
  if(e.name!=='EDGE')continue;
  const t=N.get(e.values.curve),l=N.get(t?.values.basis_curve);
  if(t?.name!=='TRIMMED_CURVE'||l?.name!=='B_CURVE')continue;
  const a=N.get(e.values.fin),b=N.get(a?.values.other),body=N.get(e.values.owner);
  const basis=N.get(l.values.nurbs),bval=basis?.values;
  const shape={basis:basis?.index??null,basisKind:basis?.name??null,rational:bval?.rational??null,
    periodic:bval?.periodic??null,closed:bval?.closed??null,degree:bval?.degree??null,
    controlCount:bval?.n_vertices??null,dim:bval?.vertex_dim??null};
  const r={edge:e.index,edgeId:e.values.node_id,body:body?.index??null,trim:t.index,trimId:t.values.node_id,curve:l.index,
    curveId:l.values.node_id,trimOwner:t.values.owner,trimGeometricOwner:t.values.geometric_owner??0,curveOwner:l.values.owner,
    curveGeometricOwner:l.values.geometric_owner??0,rawBodyKind:body?.values.body_type??null,
    rawMember:LBR(g,body?.index),shape,trimSense:t.values.sense,curveSense:l.values.sense};
  if(!shape.rational){row.push({...r,status:shape.rational===false?'nonrational basis outside scope':'rational declaration unread'});continue;}
  if(t.values.owner!==e.index){row.push({...r,status:'trim owner not EDGE'});continue;}
  if(!(a?.name==='FIN'&&b?.name==='FIN'&&a.values.edge===e.index&&b.values.edge===e.index&&
       a.values.sense==='+'&&b.values.sense==='-'&&b.values.other===a.index&&body?.name==='BODY')){
      row.push({...r,status:'unbound reciprocal FIN or BODY'});continue;
  }
  if(a.values.curve||b.values.curve){row.push({...r,status:'alternate FIN carrier'});continue;}
  const faceIds=[a,b].map(f=>{
    if(!f.values.loop)return f.values.forward||f.values.backward?false:null;
    const l=N.get(f.values.loop),face=N.get(l?.values.face);
    if(l?.name!=='LOOP'||face?.name!=='FACE'||
      ![face.values.shell,face.values.front_shell].some(s=>N.get(s)?.values.body===body.index)||
      N.get(f.values.forward)?.values.backward!==f.index||N.get(f.values.backward)?.values.forward!==f.index)return false;
    const seen=new Set();
    for(let j=l.values.fin;j&&!seen.has(j);j=N.get(j).values.forward){
     if(N.get(j)?.name!=='FIN'||N.get(j)?.values.loop!==l.index)return false;
     seen.add(j);
    }
    return seen.has(f.index)?face.index:false;
  });
  if(faceIds.includes(false)||faceIds.every(x=>x===null)){row.push({...r,status:'unbound face or loop'});continue;}
  const endpoints=[b,a].map(f=>{
     const v=N.get(f.values.vertex),p=N.get(v?.values.point);
     if(v?.name!=='VERTEX'||v.values.owner!==body.index||p?.name!=='POINT'||p.values.owner!==v.index)return null;
     return {v:v.index,p:p.index,xyz:words(p,'pvec',3)};
  });
  if(endpoints.some(x=>x===null)||endpoints[0].v===endpoints[1].v){
    row.push({...r,status:'no two distinct owned vertices'});continue;
  }
  const cn=N.get(bval.bspline_vertices),kn=N.get(bval.knots),mn=N.get(bval.knot_mult);
  if(cn?.name!=='BSPLINE_VERTICES'||kn?.name!=='KNOT_SET'||mn?.name!=='KNOT_MULT'){
    row.push({...r,status:'unread typed homogeneous basis arrays'});continue;
  }
  const mult=mn.values.mult,raw=SP.get(mn.index+':KNOT_MULT.mult');
  assert(Array.isArray(mult)&&raw&&raw.value===mult&&raw.start>=mn.start&&raw.end<=mn.end);
  const width=(raw.end-raw.start)/mult.length;
  assert(width===1||width===2||width===4);
  assert(mult.every((m,j)=>m===xt.readIntBE(raw.start+width*j,width)));
  const slots={trim1:words(t,'point_1',3),trim2:words(t,'point_2',3),
    param1:words(t,'parm_1',1),param2:words(t,'parm_2',1),knots:words(kn,'knots',kn.values.knots.length),
    controls:words(cn,'vertices',cn.values.vertices.length)};
  const legacy=[bval.degree,bval.vertex_dim,bval.rational,cn.values.vertices,kn.values.knots,mult,
                [t.values.parm_1,t.values.parm_2]];
  row.push({...r,status:'bound',endpoints,slots,mult,legacy,finOrder:[b.index,a.index],faceIds,
    multSpan:[raw.start,raw.end],controlNode:cn.index,knotNode:kn.index,multNode:mn.index});
 }
 return row;
}
let lib,BODIES;
function LBR(g,p){
 if(!BODIES||BODIES.g!==g){
   const l=lib??=library(R,S);
   BODIES={g,rows:new Map(l.bodies(g).map(q=>[q.ptr,q.member]))};
 }
 return BODIES.rows.get(p)??null;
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
    if(data.length)frames.push({...proof,data});
  }
}
assert(targets.size===0&&counts.verifiedFrames===289);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
console.log(JSON.stringify(frames));
