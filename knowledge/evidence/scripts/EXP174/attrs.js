'use strict';

// EXP-174. Follow the owner and definition pointers inside each plain XT section.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const [root, reader, maps] = process.argv.slice(2).map(s=>path.resolve(s));
const {streams} = require(path.join(reader,'src/parasolid/partition'));
const {parse} = require(path.join(reader,'src/parasolid/xt'));
const prior = require('../EXP096/localbodies-flag.json').rows;
const sha = b=>createHash('sha256').update(b).digest('hex');
const label = 'BODY_IN_LIGHTWEIGHT_PERM';

function check(raw) {
  const result = parse(raw,true);
  assert.equal(result.error,null);
  const nodes = result.nodes;
  const by = new Map(nodes.map(n=>[n.index,n]));
  const bodies = nodes.filter(n=>n.type===12);
  assert.equal(bodies.length,1);
  const body = bodies[0];
  const keys = nodes.filter(n=>n.type===79 && n.values.string===label);
  assert.equal(keys.length,Number(raw.includes(label)));
  const faces = nodes.filter(n=>n.type===14).length;
  if (!keys.length) return [body.index,null,null,null,null,faces];
  const defs = nodes.filter(n=>n.type===80 && n.values.identifier===keys[0].index);
  assert.equal(defs.length,1);
  const attrs = nodes.filter(n=>n.type===81 && n.values.definition===defs[0].index);
  assert.equal(attrs.length,1);
  const attr = attrs[0];
  assert.equal(attr.values.owner,body.index);
  const fields = attr.values.fields.filter(Boolean).map(id=>by.get(id));
  assert.equal(fields.length,1);
  const value = fields[0];
  assert.equal(value.type,82);
  assert.equal(value.values.values.length,1);
  const x = value.values.values[0];
  assert(x===0 || x===1);
  return [body.index,defs[0].index,attr.index,value.index,x,faces];
}

const rows = [];
const cache = new Map();
for (const old of prior) {
  const name = old.file;
  if (!cache.has(name)) {
    const raw = fs.readFileSync(path.join(root,name));
    const file = sha(raw);
    const map = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,file+'.json.gz'))));
    assert.equal(map.sha,file);
    cache.set(name,{file,map,parts:null,next:new Map()});
  }
  const file = cache.get(name);
  if (!file.parts) file.parts = streams(fs.readFileSync(path.join(root,name)));
  const s = file.map.streams.find(x=>x.name===old.stream);
  assert(s && s.type==='LocalBodies');
  const b = Buffer.from(file.parts[s.name]);
  const ix = file.next.get(s.id) || 0;
  file.next.set(s.id,ix+1);
  const names = s.spans.filter(([a,z,k])=>k==='localName');
  const [start,end] = names[ix];
  assert.equal(b.subarray(start+4,end).toString('utf16le'),old.name);
  const stop = names[ix+1]?.[0] ?? b.length;
  const sections = s.parts.filter(x=>end<x.start && x.end<=stop);
  assert(sections.length);
  for (let i=0;i<sections.length;i++) {
    const section = sections[i];
    const raw = Buffer.concat(section.chunks.map(([a,z])=>zlib.inflateSync(b.subarray(a+8,z))));
    assert.equal(sha(raw),section.digest);
    const flag = b.readUInt32LE(section.start-10);
    assert.equal(flag,old.flag);
    const values = check(raw);
    if (!old.error) {
      const prev = old.bodies[i];
      assert.equal(prev.bodyIndex,values[0]);
      assert.equal(prev.lightweightPermanent?.[0] ?? null,values[4]);
    }
    rows.push([file.file.slice(0,8),s.id,ix,i,section.start,flag,...values,Number(!!old.error)]);
  }
}
console.log(JSON.stringify(rows));
