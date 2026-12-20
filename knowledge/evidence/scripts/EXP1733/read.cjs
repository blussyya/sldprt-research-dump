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
 const by=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.map(r=>[r.node+':'+r.label,r]));
 const rr=[],C={};
 const span=(n,k)=>spans.get(n.index+':'+n.name+'.'+k);
 const scoped=new Set(g.nodes.filter(n=>n.name==='SURFACE_DATA').map(n=>n.index));
 const u64=(n,a)=>xt.readDoubleBE(a);
 const point=(n,key)=>{const p=span(n,key);assert(p);return p;};
 const equals=(a,b)=>Object.is(a,b);
 for(const c of g.nodes){
   if(c.name!=='B_SURFACE')continue;
   bump(C,'surfaces');
   const n=by.get(c.values.nurbs),d=by.get(c.values.data);
   if(n?.name!=='NURBS_SURF'||d?.name!=='SURFACE_DATA'){bump(C,'failedOwner');continue;}
   const data={};let good=true;
   for(const axis of ['u','v']){
      const v=n.values,degree=v[axis+'_degree'],nv=v['n_'+axis+'_vertices'],known=v['n_'+axis+'_knots'];
      const K=by.get(v[axis+'_knots']),M=by.get(v[axis+'_knot_mult']);
      if(K?.name!=='KNOT_SET'||M?.name!=='KNOT_MULT'||v[axis+'_periodic']){
         bump(C,axis+'NotOrdinary');good=false;continue;
      }
      assert(Number.isInteger(degree)&&degree>0&&Number.isInteger(nv)&&nv>degree);
      const ks=point(K,'knots'),ms=point(M,'mult'),k=K.values.knots,m=M.values.mult;
      assert(k.length===m.length&&k.length===known&&ks.end-ks.start===8*known&&ms.end-ms.start===2*known);
      assert(k.every((v,j)=>isFinite(v)&&Number.isFinite(v)&&equals(u64(K,ks.start+8*j),v)&&(!j||k[j-1]<v)));
      assert(m.every((v,j)=>Number.isInteger(v)&&v>0&&v<=degree+1&&xt.readInt16BE(ms.start+2*j)===v));
      const L=m.reduce((a,b)=>a+b,0);
      if(L!==nv+degree+1){bump(C,axis+'LengthRefused');good=false;continue;}
      let q=0;
      const positions=[];
      for(let j=0;j<m.length;j++){
          const z=q+m[j];for(const x of [degree,nv])if(q<=x&&x<z)positions.push(j);
          q=z;
      }
      assert(positions.length===2&&positions[0]<positions[1]);
      data[axis]={domain:positions.map(j=>k[j]),source:positions.map(j=>ks.start+8*j),
          type:[degree,nv,known],outer:[k[0],k.at(-1)],multiplicity:[m[0],m.at(-1)]};
   }
   if(!good)continue;scoped.delete(d.index);
   const parts=[];
   for(const axis of ['u','v'])for(const k of ['original','extended']){
      const key=k+'_'+axis+'int';
      const p=span(d,key),w=d.values[key];
      assert(p&&p.end-p.start===16&&w?.length===2);
      const raw=[u64(d,p.start),u64(d,p.start+8)];
      assert(raw.every((x,i)=>equals(x===-3.14158e13?null:x,w[i])));
      const q=data[axis],other=data[axis==='u'?'v':'u'];
      const match=w.every((v,i)=>equals(v,q.domain[i]));
      const swapped=w.every((v,i)=>equals(v,other.domain[i]));
      const flipped=w.every((v,i)=>equals(v,q.domain[1-i]));
      const whole=w.every((v,i)=>equals(v,q.outer[i]));
      const shift=[-4,-2,2,4].flatMap(i=>p.start+i>=d.start&&p.end+i<=d.end?
            [[i,q.domain.every((v,j)=>equals(v,u64(d,p.start+i+8*j)))]]:[]);
      parts.push([key,p.start,p.end,q.source,match,swapped,flipped,whole,w.map(v=>v===null?'null':!Number.isFinite(v)?'notFinite':v===0?'zero':'finiteNonzero'),shift,q.type,q.multiplicity,w.map((v,i)=>v===null?null:Math.sign(v-q.domain[i])),w.every(Number.isFinite)&&w[0]<w[1]]);
   }
   rr.push({surface:c.index,data:d.index,parts,axisDomainsDistinct:!data.u.domain.every((v,i)=>equals(v,data.v.domain[i]))});
 }
 if(!rr.length&&!C.surfaces)return null;
 return {counts:C,unmatchedData:scoped.size,records:rr};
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
