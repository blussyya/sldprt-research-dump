'use strict';
// EXP-276. Read the length-prefixed OLE file inside ThirdPtySTGStore.
const fs = require('node:fs'), path = require('node:path'), zlib = require('node:zlib');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const [root, maps, reader, dest] = process.argv.slice(2).map(x => path.resolve(x));
const ole = require(path.join(reader, 'src/container/ole'));
const {streams} = require(path.join(reader, 'src/parasolid/partition'));
const digest = b => createHash('sha256').update(b).digest('hex');
const u32 = (b, p) => b.readUInt32LE(p);
const u16 = (b, p) => b.readUInt16LE(p);
const FREE = 0xffffffff, END = 0xfffffffe;
const counts = {}, sizes = {}, rejected = [], rows = [], seen = new Set();

function inc(o, k, n=1) {
  o[k] = (o[k] || 0)+n;
}

function chain(head, table, max=table.length) {
  const used = new Set();
  for (let p=head; p!==END; p=table[p]) {
    assert(p >= 0 && p < max && p < table.length && !used.has(p));
    used.add(p);
  }
  return [...used];
}

function inner(wrapped) {
  const b = wrapped.subarray(4);
  assert.equal(u32(wrapped, 0), b.length);
  const file = ole.read(b);
  const unit = 2**u16(b, 30);
  assert.equal(b.length%unit, 0);
  const at = x => (x+1)*unit;
  const words = (p, n) => Array.from({length:n}, (_, i) => u32(b, p+4*i));
  const spans = [[0, 4, 'length'], [4, 4+unit, 'header']];
  function put(a, n, kind) {
    if (n) spans.push([a+4, a+n+4, kind]);
  }
  const fatIds = words(76,109);
  const difat = new Set();
  for (let j=0, p=u32(b,68); j<u32(b,72); j++) {
    assert(!difat.has(p));
    difat.add(p);
    put(at(p), unit, 'difat');
    fatIds.push(...words(at(p), unit/4-1));
    p = u32(b, at(p)+unit-4);
  }
  const fat = fatIds.filter(p => p!==FREE).flatMap(p => {
    put(at(p), unit, 'fat');
    return words(at(p), unit/4);
  });
  const slots = b.length/unit-1;
  for (const p of chain(u32(b,48), fat, slots)) put(at(p), unit, 'directory');
  const minifat = u32(b,64) ? chain(u32(b,60), fat, slots).flatMap(p => {
    put(at(p), unit, 'miniFat');
    return words(at(p), unit/4);
  }) : [];
  const root = file.entries.find(e => e.type===5);
  const mini = root.size ? chain(root.start, fat, slots) : [];
  const used = new Set();
  const payloads = [];
  for (const ent of file.entries.filter(e => e.type===2)) {
    const raw = Buffer.from(file.stream(ent));
    const small = ent.size < 4096;
    const step = small ? 64 : unit;
    const xml = raw.subarray(0,5).equals(Buffer.from('<?xml'));
    payloads.push([raw.length, xml]);
    let n = 0;
    for (const p of raw.length ? chain(ent.start, small ? minifat : fat,
                                       small ? Math.ceil(root.size/64) : slots) : []) {
      if (small) {
        assert(!used.has(p));
        used.add(p);
      }
      const a = small ? at(mini[Math.floor(p*64/unit)])+(p*64)%unit : at(p);
      const w = Math.min(step, raw.length-n);
      assert(w>0 && b.subarray(a,a+w).equals(raw.subarray(n,n+w)));
      put(a, w, small ? 'miniStream' : 'stream');
      put(a+w, step-w, 'streamTail');
      n += w;
    }
    assert.equal(n, raw.length);
  }
  for (let p=0; p<slots; p++) if (fat[p]===FREE) put(at(p), unit, 'freeSector');
  for (let j=0; j<mini.length; j++) {
    const a = at(mini[j]);
    for (let k=0; k<unit; k+=64) {
      const id = (j*unit+k)/64;
      if (used.has(id)) continue;
      if (id*64>=root.size) put(a+k,64,'miniRootTail');
      else if (minifat[id]===FREE) put(a+k,64,'freeMini');
    }
  }
  spans.sort((x,y)=>x[0]-y[0]);
  assert.equal(spans[0][0],0);
  assert.equal(spans.at(-1)[1],wrapped.length);
  assert(spans.every((row,i)=>row[0]<row[1] && (!i || row[0]===spans[i-1][1])));
  payloads.sort((x,y)=>x[0]-y[0]);
  return [spans,payloads];
}

function fromMap(b, map, id) {
  const parts = [];
  for (const [a,z,kind,key,offset] of map.spans) {
    if (key!==id) continue;
    if (kind==='deflate') parts.push([0,zlib.inflateRawSync(b.subarray(a,z))]);
    else if (kind==='stream' || kind==='miniStream') parts.push([offset,b.subarray(a,z)]);
  }
  return Buffer.concat(parts.sort((a,b)=>a[0]-b[0]).map(x=>x[1]));
}

for (const folder of ['new','online','original']) {
  const dir = path.join(root,'test files '+folder);
  for (const rel of fs.readdirSync(dir,{recursive:true}).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const b = fs.readFileSync(path.join(dir,rel)), id=digest(b);
    if (seen.has(id)) continue;
    seen.add(id);
    const m = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,id+'.json.gz'))));
    const candidates = m.streams.filter(s=>s.type==='ThirdPtySTGStore');
    if (!candidates.length) continue;
    const source = streams(b);
    for (const s of candidates) {
      const raw = Buffer.from(source[s.name]);
      assert(raw.equals(fromMap(b,m,s.id)));
      inc(counts,'wrapperStreams');
      inc(counts,'wrapperBytes',raw.length);
      let r;
      try { r=inner(raw); }
      catch (e) { rejected.push([id.slice(0,8),s.id,m.version,e.code || 'reader']); continue; }
      const [spans,payloads]=r;
      inc(counts,'closed');
      inc(counts,'withoutPayload',!payloads.length ? 1 : 0);
      inc(counts,'innerPayloads',payloads.length);
      inc(counts,'xmlPayloads',payloads.filter(v=>v[1]).length);
      for (const [a,z,k] of spans) inc(sizes,k,z-a);
      const shifted=Buffer.from(raw);
      shifted.writeUInt32LE(u32(shifted,0)+1);
      assert.throws(()=>inner(shifted));
      assert.throws(()=>inner(raw.subarray(0,raw.length-1)));
      inc(counts,'lengthControlsRejected',2);
      rows.push([id,s.id,m.version,spans,payloads]);
    }
  }
}
rows.sort((a,b)=>a[0].localeCompare(b[0]) || a[1]-b[1]);
const raw=Buffer.from(JSON.stringify(rows));
fs.writeFileSync(dest,zlib.gzipSync(raw));
console.log(JSON.stringify({counts,bytesByRange:sizes,rejected,rangesSHA256:digest(raw)},null,2));
