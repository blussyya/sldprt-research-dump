'use strict';

// EXP-169. Keep physical offsets, stream offsets and XT offsets in separate ledgers.
const fs = require('node:fs'), path = require('node:path'), zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');
const [root, reader, out] = process.argv.slice(2).map(s => path.resolve(s));
const src = p => require(path.join(reader, 'src', p));
const modern = src('container/modern'), ole = src('container/ole');
const {blast} = src('container/blast'), {saved} = src('container/history');
const {GUID} = src('parasolid/partition'), xt = src('parasolid/xt');
const sha = b => createHash('sha256').update(b).digest('hex');
const u = (b,i) => b.readUInt32LE(i), h = (b,i) => b.readUInt16LE(i);
const limit = 128 * 1024 * 1024;
const bytes = m => Object.values(m).reduce((a,b) => a+b, 0);
function add(m,k,n=1) { m[k] = (m[k] || 0) + n; }
function tally(m,k,n) {
  if (!Object.hasOwn(m,k)) m[k] = {count:0, bytes:0};
  m[k].count++;
  m[k].bytes += n;
}
function close(book, size, totals, gap) {
  book.sort((a,b) => a[0]-b[0]);
  const rows = [];
  let pos = 0;
  function put(row) {
    const [a,b,k] = row;
    assert.equal(pos,a);
    assert(b>a && b<=size, JSON.stringify(row));
    add(totals,k,b-a);
    rows.push(row);
    pos = b;
  }
  for (const row of book) {
    if (row[0] > pos) put([pos,row[0],gap]);
    put(row);
  }
  if (pos<size) put([pos,size,gap]);
  assert.equal(pos,size);
  return rows;
}
function inflate(raw,size,packed) {
  const fn = packed ? zlib.inflateSync : zlib.inflateRawSync;
  const {buffer,engine} = fn(raw,{info:true,maxOutputLength:limit});
  assert.equal(engine.bytesWritten,raw.length);
  assert.equal(buffer.length,size);
  return buffer;
}
function directory(b,book) {
  const table = modern.readDirectory(b);
  assert(table && table.length);
  let count = 0;
  for (let p=b.length-22;p>=8;p--) {
    if (u(b,p+4) || h(b,p+20) || h(b,p+8)!==table.length || h(b,p+10)!==table.length) continue;
    const first = 8+u(b,p+16);
    if (first + u(b,p+12)!==p) continue;
    let q = first, entryId=0;
    for (const e of table) {
      assert.equal(u(b,q+42)+8,e.header);
      const next = q+46+h(b,q+28)+h(b,q+30)+h(b,q+32);
      book.push([q,next,'central',entryId++]);
      q = next;
    }
    assert(q<=p);
    book.push([p,p+22,'end']);
    count++;
  }
  assert.equal(count,1);
  book.push([0,8,'fileHeader']);
  return table.map(({name,compSize,size,crc,dataStart,header},id) => {
    const end = dataStart+compSize;
    book.push([header,dataStart,'local',id]);
    if (compSize) book.push([dataStart,end,'deflate',id]);
    const raw = inflate(b.subarray(dataStart,end),size,false);
    assert.equal(zlib.crc32(raw),crc);
    return {id,name,raw};
  });
}
function compound(b,book) {
  const check = ole.read(b);
  const unit = 2**h(b,30), free = 0xffffffff, end = 0xfffffffe;
  assert.equal(b.length%unit,0);
  const at = i => (i+1)*unit;
  const words = (p,n) => Array.from({length:n},(_,i)=>u(b,p+4*i));
  book.push([0,unit,'oleHeader']);
  const fatIds = words(76,109);
  for (let i=0,s=u(b,68);i<u(b,72);i++) {
    const a = at(s);
    book.push([a,a+unit,'difat']);
    fatIds.push(...words(a,unit/4-1));
    s = u(b,a+unit-4);
  }
  const fat = fatIds.filter(s=>s!==free).flatMap(s => {
    const a = at(s);
    book.push([a,a+unit,'fat']);
    return words(a,unit/4);
  });
  function chain(s,t=fat) {
    const seen = new Set();
    for (;s!==end;s=t[s]) {
      assert(s<t.length && !seen.has(s));
      seen.add(s);
    }
    return Array.from(seen);
  }
  const dirs = chain(u(b,48));
  for (const s of dirs) book.push([at(s),at(s)+unit,'directory']);
  const mf = u(b,64) ? chain(u(b,60)).flatMap(s => {
    book.push([at(s),at(s)+unit,'miniFat']);
    return words(at(s),unit/4);
  }) : [];
  const root = check.entries.find(e=>e.type===5);
  const mini = root.size ? chain(root.start) : [];
  const result = [], usedMini=new Set();
  for (const e of check.entries.filter(e=>e.type===2)) {
    const id=result.length, raw=Buffer.from(check.stream(e));
    let pos=0;
    const step=e.size<4096 ? 64 : unit;
    for (const s of !e.size?[]:chain(e.start,step===64?mf:fat)) {
      if (step===64) usedMini.add(s);
      const a = step===64 ? at(mini[Math.floor(s*64/unit)]) + (s*64)%unit : at(s);
      const n=Math.min(step,e.size-pos);
      assert(raw.subarray(pos,pos+n).equals(b.subarray(a,a+n)));
      book.push([a,a+n,step===64?'miniStream':'stream',id,pos]);
      if (n<step) book.push([a+n,a+step,'sectorTail']);
      pos+=n;
    }
    assert.equal(pos,e.size);
    result.push({id,name:e.name,raw});
  }
  for (let i=0;i<b.length/unit-1;i++) if (fat[i]===free) book.push([at(i),at(i)+unit,'freeSector']);
  for (let j=0;j<mini.length;j++) {
    const a=at(mini[j]);
    for (let k=0;k<unit;k+=64) {
      const id=(j*unit+k)/64;
      if (usedMini.has(id)) continue;
      if (id*64>=root.size) book.push([a+k,a+k+64,'miniRootTail']);
      else if (mf[id]===free) book.push([a+k,a+k+64,'freeMini']);
    }
  }
  return result;
}

function frames(b) {
  const rows = [];
  for (let g=b.indexOf(GUID);g>=0;g=b.indexOf(GUID,g+1)) {
    const start=g===0?0:g-4;
    const end=g===0?b.length:g+u(b,start);
    assert(g===0 || g>=4);
    assert(end<=b.length && end>=g+24);
    const chunks=[], parts=[];
    let p=g+16, size=0;
    while (p<end-8) {
      const n=u(b,p), k=u(b,p+4);
      assert(k>0 && p+8+k<=end-8 && size+n<=limit);
      const raw=inflate(b.subarray(p+8,p+8+k),n,true);
      chunks.push([p,p+8+k,size,size+n]);
      parts.push(raw);
      p+=8+k;
      size+=n;
    }
    assert.equal(p,end-8);
    assert.equal(b.readBigUInt64LE(p),0n);
    rows.push({start,end,chunks,body:Buffer.concat(parts)});
  }
  return rows;
}
const {delta} = require('./stages');
const {archive} = require('./archive');
const {extractDisplayLists} = src('display');
function display(raw,legacy,book) {
  const {faces,rejected,overlays}=extractDisplayLists(raw,legacy);
  for (const x of faces) {
    book.push([x.offset,x.geometryEnd,'displayGeometry']);
    if (x.metadata) book.push([x.geometryEnd,x.metadata.end,'displayMetadata']);
  }
  return {faces:faces.length,rejected:rejected.length,overlays:overlays.length};
}
function inspect(b,prev) {
  const q=xt.parse(b,true);
  const kind=(q.header?.description.match(/TRANSMIT FILE(?: \((\w+)\))?/)||[])[1]||'plain';
  const schema=q.header?.schema;
  if (kind==='deltas') {
    const d=delta(b,prev,xt);
    return [{kind,schema,n:b.length,...d},null];
  }
  const rec={},fields={};
  let cursor=0;
  for (const f of q.spans) {
    assert.equal(cursor,f.start);
    assert(f.end>=cursor && f.end<=b.length);
    cursor=f.end;
    add(fields,f.node?'values':f.label,f.end-f.start);
  }
  for (const v of q.nodes) tally(rec,v.type,v.end-v.start);
  if (!q.error) {
    assert.equal(cursor,b.length);
    assert.equal(q.consumed,b.length);
    assert(q.terminated);
  }
  const refs={};
  for (const v of q.unresolved) add(refs,v.field);
  const r={kind,schema,n:b.length,covered:cursor,fields,rec,unresolved:q.unresolved.length,refs,error:q.error};
  if (process.env.DETAIL) {
    r.spans=q.spans.map(s=>[s.start,s.end,s.label,s.node]);
  }
  return [r,{bytes:b,parsed:q}];
}
function family(name) {
  return name.split('/').pop().replace(/Config-\d+/ig,'Config-N').replace(/_VERSION_\d+/g,'_VERSION_N');
}
function readStream({id,name,raw:b},legacy) {
  const n=b.length, type=family(name);
  const r={id,name,type,n,parts:[],totals:{}}, book=[];
  const entries=frames(b);
  if (!entries.length && n && (/__Zip$/.test(name)||/^Config-\d+-Body$/.test(name))) {
    const offset=/__Zip$/.test(name)?0:4;
    if (offset) assert.equal(n,u(b,0)+4);
    const {data,consumed}=blast(b.subarray(offset),{maxOutput:limit});
    assert.equal(consumed+offset,n);
    entries.push({start:0,end:n,mode:'implode',body:data});
  } else if (n>=24 && u(b,0)+4===n && b[4]===66 && b.toString('ascii',9,24)===': TRANSMIT FILE') {
    entries.push({start:0,end:n,mode:'bare',body:b.subarray(4)});
  }
  archive(b,type,entries,book);
  if (type==='History' && book.at(-1)[2]==='historyTail') r.tail=b.subarray(-22).toString('hex');
  if (type==='DisplayLists') r.display=display(b,legacy,book);
  let prev;
  for (const e of entries) {
    const {start,end,body,chunks}=e;
    const mode=e.mode||(chunks[0]?.[0]===16?'wrapper':'frame');
    book.push([start,end,mode,r.parts.length]);
    let part={kind:'opaque',n:body.length,covered:0};
    if (body.toString('latin1',0,4)==='PS\0\0' || mode==='bare') [part,prev]=inspect(body,prev);
    if (type.startsWith('DisplayLists__')) {
      const displayBook=[],counts={};
      part.display=display(body,true,displayBook);
      part.spans=close(displayBook,body.length,counts,'outside');
      part.kind='display';
      part.totals=counts;
      part.covered=body.length-(counts.outside||0);
    }
    r.parts.push({start,end,mode,chunks,digest:sha(body),...part});
  }
  r.spans=close(book,n,r.totals,'outside');
  assert.equal(n,bytes(r.totals));
  return r;
}
function run(f) {
  const b=fs.readFileSync(path.join(root,f)), file={sha:sha(b),size:b.length};
  const book=[];
  const isOle=modern.isOLE2(b);
  file.container=isOle?'ole':'modern';
  const ent=(isOle?compound:directory)(b,book);
  file.totals={};
  file.spans=close(book,b.length,file.totals,isOle?'oleGap':'modernGap');
  assert.equal(bytes(file.totals),b.length);
  const names=isOle?ole.read(b).entries.map(e=>e.name):ent.map(e=>e.name);
  const version=saved(names,n=>ent.find(e=>e.name===n).raw);
  file.version=version.version;
  file.nonzero={};
  for (const [a,z,k] of file.spans) {
    if (!['sectorTail','miniRootTail','freeSector','freeMini','oleGap','modernGap'].includes(k)) continue;
    let n=0;
    for (let p=a;p<z;p++) if (b[p]) n++;
    add(file.nonzero,k,n);
  }
  file.streams=ent.map(e=>readStream(e,isOle));
  return file;
}
let failed=false;
const files=['new','online','original'].flatMap(group=>{
  const p='test files '+group;
  return fs.readdirSync(path.join(root,p),{recursive:true})
    .filter(s=>/\.sldprt$/i.test(s) && !s.startsWith('not-a-part/')).map(f=>p+'/'+f);
}).sort();
fs.mkdirSync(out,{recursive:true});
for (const f of files) {
  if (process.env.MATCH && !f.includes(process.env.MATCH)) continue;
  try {
    const r=run(f);
    fs.writeFileSync(path.join(out,r.sha+'.json.gz'),zlib.gzipSync(JSON.stringify(r)));
    const parts=r.streams.flatMap(s=>s.parts);
    for (const k of parts.filter(x=>x.error || Object.keys(x.mismatch||{}).length)) {
      console.error(f,k.kind,k.n,k.error,k.mismatch);
      failed=true;
    }
    console.log('ok',r.sha.slice(0,8),parts.length);
  } catch (e) { console.error(f,e.stack);process.exitCode=1; }
}
if (failed) process.exitCode=1;
