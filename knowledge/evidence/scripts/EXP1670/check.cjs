'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC]=process.argv.slice(2,6).map(x=>path.resolve(x));
const ranges=process.argv[6]==='--ranges';
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),
      O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),H=require(R+'/src/container/history');
const library=require(S+'/EXP1284/native_selection.cjs').library;
const sha=b=>createHash('sha256').update(b).digest('hex'), G=Buffer.from(P.GUID);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const words=x=>Array.isArray(x)?x.flat(Infinity):[x];
const bump=(t,k,n=1)=>{t[k]=(t[k]??0)+n;};
const geometry={
  POINT:'pvec', LINE:'pvec direction', CIRCLE:'centre normal x_axis radius',
  ELLIPSE:'centre normal x_axis major_radius minor_radius',
  PLANE:'pvec normal x_axis', CYLINDER:'pvec axis x_axis radius',
  CONE:'pvec axis x_axis radius sin_half_angle cos_half_angle',
  SPHERE:'centre axis x_axis radius', TORUS:'centre axis x_axis major_radius minor_radius',
  SPUN_SURF:'base axis start end start_param end_param x_axis scale',
  SWEPT_SURF:'sweep scale', OFFSET_SURF:'offset scale',
  TRIMMED_CURVE:'point_1 point_2 parm_1 parm_2'
};
const spline={
  NURBS_CURVE:'degree n_vertices vertex_dim n_knots rational periodic closed',
  NURBS_SURF:'u_degree v_degree n_u_vertices n_v_vertices vertex_dim n_u_knots n_v_knots rational u_periodic v_periodic u_closed v_closed',
  BSPLINE_VERTICES:'vertices', KNOT_SET:'knots', KNOT_MULT:'mult'
};
const labels=obj=>new Set(Object.entries(obj).flatMap(([k,s])=>s.split(' ').map(f=>k+'.'+f)));
const geo=labels(geometry),spl=labels(spline),targets=new Map(),frames=[],fields={},labelKinds={};
const counts={},endian={},rejected={},splineCount={},otherLabels={},codes={},controls={shiftedNonzeroReads:0,shiftedNonzeroMatches:0,oppositeEndianReads:0,oppositeEndianMatches:0};
const rangeHash=createHash('sha256');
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
function guardedSplines(g){
  const N=new Map(g.nodes.map(n=>[n.index,n]));
  const result=new Set(),bad=new Set();
  for(const n of g.nodes){
    if(!['NURBS_CURVE','NURBS_SURF'].includes(n.name))continue;
    const v=n.values,curve=n.name==='NURBS_CURVE';
    const degree=curve?[v.degree]:[v.u_degree,v.v_degree];
    const size=curve?[v.n_vertices]:[v.n_u_vertices,v.n_v_vertices];
    const nKnots=curve?[v.n_knots]:[v.n_u_knots,v.n_v_knots];
    const periodic=curve?[v.periodic]:[v.u_periodic,v.v_periodic];
    const dims=typeof v.rational==='boolean'&&(v.rational?[3,4]:[2,3]).includes(v.vertex_dim);
    const control=N.get(v.bspline_vertices);
    const multi=(curve?[v.knot_mult]:[v.u_knot_mult,v.v_knot_mult]).map(i=>N.get(i));
    const knots=(curve?[v.knots]:[v.u_knots,v.v_knots]).map(i=>N.get(i));
    const involved=[n,control,...multi,...knots].filter(Boolean);
    const linked=control?.name==='BSPLINE_VERTICES'&&knots.every(x=>x?.name==='KNOT_SET')
        &&multi.every(x=>x?.name==='KNOT_MULT');
    const coordWidth=size.reduce((a,b)=>a*b,1)*v.vertex_dim;
    const arrays=linked&&Number.isSafeInteger(coordWidth)&&coordWidth>0&&control.values.vertices?.length===coordWidth
        &&control.values.vertices.every(Number.isFinite);
    const bounds=degree.every((d,i)=>Number.isInteger(d)&&d>=1&&size[i]>=d+1&&Number.isInteger(nKnots[i])&&nKnots[i]>=2);
    const knotsValid=linked&&bounds&&knots.every((x,i)=>{
      const k=x.values.knots,m=multi[i].values.mult;
      return k?.length===nKnots[i]&&m?.length===k.length
          &&k.every((v,j)=>Number.isFinite(v)&&(!j||k[j-1]<v))
          &&m.every(a=>Number.isInteger(a)&&a>0&&a<=degree[i]+1)
          &&(periodic[i]===true||m.reduce((x,y)=>x+y,0)===size[i]+degree[i]+1);
    });
    const reason=!linked?'unresolvedTypedArray':!dims||!arrays?'coordinateCountOrField':!knotsValid?'knotCountOrderOrMultiplicity':null;
    bump(splineCount,n.name+'.'+(reason??'checked'));
    for(const a of involved)(reason?bad:result).add(a.index);
  }
  for(const id of bad)result.delete(id);
  return result;
}
function inspect(b,g,r){
  assert.equal(g.header.schema,r.schema);
  const le=g.header.littleEndian, splines=guardedSplines(g);
  const buf=Buffer.alloc(8),picked=[];
  for(const span of g.spans){
    if(!(geo.has(span.label)||(spl.has(span.label)&&splines.has(span.node))))continue;
    const {start,end,kind,label,node}=span;
    if(start===end){bump(rejected,'emptySpan');continue;}
    const v=words(span.value),width=({l:1,n:2,d:4,f:8,v:8,h:8,i:8,b:8})[kind];
    assert(width&&start+width*v.length===end&&start>=0&&end<=b.length);
    for(const [i,x] of v.entries()){
      const offset=start+i*width;
      let raw;
      if(width===8){
        raw=le?b.readDoubleLE(offset):b.readDoubleBE(offset);
        const want=x===null?-3.14158e13:x;
        assert(Number.isFinite(want)&&Object.is(want,raw));
        if(le)buf.writeDoubleLE(want);else buf.writeDoubleBE(want);
        assert(buf.equals(b.subarray(offset,offset+8)));
        if(x!==null&&x!==0){
          for(const shift of [-4,-2,2,4])if(offset+shift>=0&&offset+shift+8<=b.length){
            bump(controls,'shiftedNonzeroReads');
            if(buf.equals(b.subarray(offset+shift,offset+shift+8)))bump(controls,'shiftedNonzeroMatches');
          }
          bump(controls,'oppositeEndianReads');
          const swap=le?b.readDoubleBE(offset):b.readDoubleLE(offset);
          if(Object.is(swap,x))bump(controls,'oppositeEndianMatches');
        }
      }else{
        raw=width===4?(le?b.readInt32LE(offset):b.readInt32BE(offset)):
            width===2?(le?b.readInt16LE(offset):b.readInt16BE(offset)):b[offset];
        const want=x===null?-32764:kind==='l'?Number(x):x;
        assert(Object.is(raw,want));
      }
      bump(counts,'checkedRawWords');
      if(x===null)bump(counts,'nullWords');
    }
    picked.push([start,end,'localXT.'+label,kind,node]);
    bump(labelKinds,label+'.'+kind);
  }
  assert(picked.every((p,i)=>!i||picked[i-1][1]<=p[0]));
  let k=0,take=0;
  const edits=[],retained={};
  for(const [a,q,label,kind,node] of picked){
    while(r.labels[k][1]<=a)k++;
    let j=k,covered=0;
    for(;j<r.labels.length&&r.labels[j][0]<q;j++){
      const [x,y,prior]=r.labels[j],lo=Math.max(x,a),hi=Math.min(y,q);
      assert(lo<hi);
      covered+=hi-lo;
      if(prior!=='plain'){bump(retained,prior,hi-lo);bump(otherLabels,prior,hi-lo);continue;}
      edits.push([lo,hi,label,kind,node]);take+=hi-lo;bump(fields,label,hi-lo);
    }
    assert(covered===q-a);
  }
  assert(edits.every((p,i)=>!i||edits[i-1][1]<=p[0]));
  const row=JSON.stringify([r.h,r.stream,r.frame,edits]);
  const assignmentDigest=sha(Buffer.from(row));
  if(ranges)console.log(row);
  return {take,spans:edits.length,assignmentDigest,retained};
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
    bump(endian,g.header.littleEndian?'le':'be');
    const q=inspect(xt,g,t);
    bump(counts,'mappedSpans',q.spans);bump(counts,'mappedPlainBytes',q.take);
    bump(codes,t.code,q.take);
    frames.push({...proof,byteOrder:g.header.littleEndian?'le':'be',...q,remainderPlain:prior-q.take});
  }
}
assert.equal(targets.size,0);
frames.sort((a,b)=>a.h.localeCompare(b.h)||a.stream-b.stream||a.frame-b.frame);
for(const r of frames)if(r.assignmentDigest)rangeHash.update(r.assignmentDigest+'\n');
if(!ranges)console.log(JSON.stringify({counts,endian,fields,labelKinds,rejected,splineCount,otherLabels,codes,controls,
    orderedAssignmentDigest:rangeHash.digest('hex'),frames}));
