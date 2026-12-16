'use strict';

// EXP-179. Read the integer attribute on each ghost body.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const [root,reader,maps] = process.argv.slice(2).map(s=>path.resolve(s));
const {blast} = require(path.join(reader,'src/container/blast'));
const xt = require(path.join(reader,'src/parasolid/xt'));

const sha = b=>createHash('sha256').update(b).digest('hex');
const files = ['new','online','original'].flatMap(g=>{
  const base = path.join(root,'test files '+g);
  return fs.readdirSync(base,{recursive:true}).filter(f=>/\.sldprt$/i.test(f) &&
    !f.includes('not-a-part')).sort().map(f=>path.join(base,f));
});
function unpack(s,b,r) {
  let raw;
  if (r.mode==='implode') {
    raw = blast(b.subarray(s.name.endsWith('__Zip')?0:4),{maxOutput:128*1024*1024}).data;
  } else if (r.mode==='bare') raw = b.subarray(4);
  else raw = Buffer.concat(r.chunks.map(([a,z])=>zlib.inflateSync(b.subarray(a+8,z))));
  assert.equal(sha(raw),r.digest);
  return Buffer.from(raw);
}
function streams(f,b) {
  const buffers = f.streams.map(s=>Buffer.alloc(s.n));
  for (const [a,z,k,i,p] of f.spans) {
    if (k==='stream'||k==='miniStream') b.copy(buffers[i],p,a,z);
    if (k==='deflate') buffers[i] = zlib.inflateRawSync(b.subarray(a,z));
  }
  return buffers;
}
const rows = [];
for (const file of files) {
  const b = fs.readFileSync(file), id = sha(b), d = id.slice(0,8);
  const f = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,id+'.json.gz'))));
  assert.equal(f.sha,id);
  const buffers = streams(f,b);
  for (const s of f.streams) {
    if (s.type!=='Config-N-GhostPartition') continue;
    assert.equal(s.parts.length,1);
    const raw = unpack(s,buffers[s.id],s.parts[0]);
    const q = xt.parse(raw,true);
    assert.equal(q.error,null);
    const live = new Map(q.nodes.map(n=>[n.index,n]));
    const bodies = q.nodes.filter(n=>n.type===12);
    const keys = [];
    const sizes = new Map(bodies.map(n=>[n.index,[0,0,0,0]]));
    for (const n of q.nodes) {
      if (![14,16,18,29].includes(n.type)) continue;
      let owner = live.get(n.type===14?n.values.shell:n.values.owner);
      if (n.type===29) {
        assert.equal(owner.type,18);
        assert.equal(owner.values.point,n.index);
        owner = live.get(owner.values.owner);
      } else if (n.type===18) {
        const point = live.get(n.values.point);
        assert.equal(point.type,29);
        assert.equal(point.values.owner,n.index);
      }
      if (owner.type===13) owner = live.get(owner.values.body);
      assert.equal(owner.type,12);
      const counts = sizes.get(owner.index);
      if (n.type===29) {
        if (n.values.pvec.every(x=>x===0)) counts[3]++;
      } else counts[(n.type-14)/2]++;
    }
    for (const instance of q.nodes.filter(n=>n.type===81)) {
      const def = live.get(instance.values.definition);
      if (live.get(def.values.identifier)?.values.string!=='GHOST_REF_BODY_ID_2001') continue;
      assert.equal(def.type,80);
      assert.equal(live.get(def.values.identifier).type,79);
      const owner = live.get(instance.values.owner);
      assert.equal(owner.type,12);
      assert.equal(instance.values.fields.length,2);
      assert.equal(instance.values.fields[0],0);
      const field = live.get(instance.values.fields[1]);
      assert.equal(field.type,82);
      assert.equal(field.values.values.length,1);
      keys.push([field.values.values[0],owner.index,instance.index,field.index,...sizes.get(owner.index)]);
    }
    assert.deepEqual(keys.map(k=>k[1]).sort((a,b)=>a-b),bodies.map(n=>n.index).sort((a,b)=>a-b));
    assert.equal(new Set(keys.map(k=>k[0])).size,keys.length);
    rows.push([d,s.id,bodies.length,keys]);
  }
}
console.log(JSON.stringify(rows));
