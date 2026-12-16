'use strict';

// EXP-178. Match GUID strings to their XT owners at the stage that wrote the string.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const [root,reader,maps,output] = process.argv.slice(2).map(s=>path.resolve(s));
const {blast} = require(path.join(reader,'src/container/blast'));
const xt = require(path.join(reader,'src/parasolid/xt'));
const {delta} = require('../EXP169/stages');
const sha = b=>createHash('sha256').update(b).digest('hex');
const tag = /(?:COPIED-)?[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}/g;
const files = ['new','online','original'].flatMap(g=>{
  const base = path.join(root,'test files '+g);
  return fs.readdirSync(base,{recursive:true}).filter(f=>/\.sldprt$/i.test(f) &&
    !f.includes('not-a-part')).sort().map(f=>path.join(base,f));
});
const stats = {}, breakdown = {}, checks = {oneDigit:0}, codes = {}, distinct = new Set();
const name = 'SW_INTERNAL_BODY_NAME';
const rows = [];
const index = new Map();
const keys = zlib.gunzipSync(fs.readFileSync(path.join(__dirname,'../EXP177/ranges.json.gz')));
assert.equal(sha(keys),require('../EXP177/counts.json').rangesSHA256);
for (const [d,i,expanded,spans] of JSON.parse(keys)) index.set(d+':'+i,{expanded,spans});
process.env.DETAIL = '1';
function add(dest,key,n=1) {
  dest[key] = (dest[key]||0)+n;
}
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
function lookup(d,f,buffers) {
  const visual = new Map(), features = new Map();
  for (const s of f.streams) {
    const item = index.get(d+':'+s.id);
    if (!item || s.type==='Config-N-DownstreamIdData') continue;
    let b = buffers[s.id];
    if (item.expanded) b = unpack(s,b,s.parts[0]);
    for (const [a,z,k] of item.spans) {
      if (k==='count') continue;
      const tail = k==='entry'?2:0;
      assert.equal(z-a,4+2*b[a+3]+tail);
      const text = b.toString('utf16le',a+4,z-tail);
      if (k==='entry') visual.set(text,[s.id,a,b.readUInt16LE(z-2)]);
      else {
        if (!features.has(text)) features.set(text,[]);
        features.get(text).push([s.id,a]);
      }
    }
  }
  return {visual,features};
}
function owners(ctx,live,touched,stage) {
  const fields = new Map();
  for (const n of live.values()) {
    if (n.type!==81) continue;
    for (const target of n.values.fields) {
      if (!target) continue;
      if (!fields.has(target)) fields.set(target,[]);
      fields.get(target).push(n);
    }
  }
  const {d,s,r,visual,features,hits,version} = ctx;
  for (const n of touched) {
    if (n.type!==84) continue;
    const value = n.values.values;
    const a = n.end-value.length;
    if (!hits.has(a)) continue;
    assert.equal(hits.get(a),value);
    assert(a>n.start);
    hits.delete(a);
    const list = fields.get(n.index);
    assert.equal(list?.length,1);
    const attr = list[0], def = live.get(attr.values.definition), owner = live.get(attr.values.owner);
    assert.equal(def.type,80);
    const identifier = live.get(def.values.identifier);
    assert.equal(identifier.type,79);
    assert.equal(identifier.values.string,name);
    assert.equal(attr.type,81);
    assert.equal(attr.values.fields[0],n.index);
    assert([12,14].includes(owner.type));
    assert(value.length===36 || value.length===43);
    const kind = owner.type===14?'face':'body';
    let body = owner;
    if (owner.type===14) {
      const shell = live.get(owner.values.shell);
      assert.equal(shell.type,13);
      const region = live.get(shell.values.region);
      assert.equal(region.type,19);
      body = live.get(region.values.body);
      assert.equal(body.type,12);
      assert.equal(shell.values.body,body.index);
      assert(Number.isInteger(owner.values.node_id) && owner.values.node_id>0);
      add(checks,'shellBody');
    }
    const v = visual.get(value) || null, refs = features.get(value) || [];
    const short = value.startsWith('COPIED-')?value.slice(7):'COPIED-'+value;
    const changed = value.slice(0,-1)+(value.endsWith('0')?'1':'0');
    if (visual.has(changed) || features.has(changed)) add(checks,'oneDigit');
    if (!v && visual.has(short)) add(checks,'prefixVisual');
    if (!refs.length && features.has(short)) add(checks,'prefixFeature');
    if (value.startsWith('COPIED-')) add(stats,'copied');
    add(stats,kind);
    add(stats,r.kind);
    add(stats,'visual',Number(!!v));
    add(stats,'feature',Number(!!refs.length));
    add(stats,'both',Number(!!v && !!refs.length));
    add(stats,'repeatedFeature',Number(refs.length>1));
    add(codes,version);
    distinct.add(d);
    add(breakdown,[s.type,r.kind,kind,Number(!!v),Number(!!refs.length)].join('/'));
    rows.push([d,s.id,r.start,stage,a,n.end,n.index,attr.index,def.index,identifier.index,
      owner.type,owner.index,owner.values.node_id??null,v,refs,body.index]);
  }
}
function changes(ctx,base,b) {
  // EXP-169 supplies the field offsets. A delta pointer has a one-byte tag.
  const q = delta(b,base,xt);
  assert(!q.error && !Object.keys(q.mismatch).length);
  const current = new xt.Reader(b,true);
  current.header();
  function read([start,end,type,index,mark,spans]) {
    const values = {};
    for (const [a,z,k,t] of spans) {
      if ((type===79 && k==='string') || (type===84 && k==='values')) {
        assert.equal(z,end);
        values[k] = b.toString('latin1',a,z);
      } else if ((type===81 && ['owner','fields','definition'].includes(k)) ||
                 (type===80 && k==='identifier') || (type===14 && k==='shell') ||
                 (type===13 && ['region','body'].includes(k)) || (type===19 && k==='body')) {
        current.p = a;
        const ptrs = [];
        while (current.p<z) {
          ptrs.push(current.ptr());
          assert(current.byte()<2);
        }
        assert.equal(current.p,z);
        if (k!=='fields') assert.equal(ptrs.length,1);
        values[k] = k==='fields'?ptrs:ptrs[0];
      } else if (type===14 && k==='node_id') values[k] = b.readInt32BE(a);
    }
    return {start,end,index,type,values};
  }
  let group;
  const stages = new Map(q.stages.map(s=>[s.id,s]));
  for (const span of q.spans) {
    const [a,z,k,j] = span;
    if (k==='stage') {
      group = stages.get(j);
      Object.assign(group,{nodes:[],removed:[]});
    } else if (typeof k==='number') group.nodes.push(read(span));
    else if (k==='removed') {
      current.p = a;
      assert.equal(group.id,j);
      for (let id=current.ptr();id;id=current.ptr()) group.removed.push([id,current.num('n')]);
      assert.equal(current.p+4,z);
    }
  }
  function apply(live,s) {
    assert.equal(s.nodes.length,s.ins+s.repl);
    assert.equal(s.removed.length,s.del);
    for (const [id,t] of s.removed) {
      assert.equal(live.get(id).type,t);
      live.delete(id);
    }
    for (const n of s.nodes) live.set(n.index,n);
    assert.equal(live.size,s.live);
    if (s.nodes.some(n=>n.type===84 && ctx.hits.has(n.end-n.values.values.length))) {
      owners(ctx,live,s.nodes,s.id);
    }
  }
  const live = new Map(base.parsed.nodes.map(n=>[n.index,n]));
  for (let s=stages.get(q.first);s.to;s=stages.get(s.to)) {
    apply(live,s);
    if (s.extra[0]) {
      const side = new Map(live);
      for (let id=s.extra[0];id;id=stages.get(id).prev) apply(side,stages.get(id));
    }
  }
}
for (const file of files) {
  const b = fs.readFileSync(file), id = sha(b), d = id.slice(0,8);
  const f = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,id+'.json.gz'))));
  assert.equal(f.sha,id);
  const buffers = streams(f,b), matches = lookup(d,f,buffers);
  for (const s of f.streams) {
    let partition;
    for (const r of s.parts) {
      if (!['plain','partition','deltas'].includes(r.kind)) continue;
      add(stats,'sections');
      const raw = unpack(s,buffers[s.id],r);
      if (r.kind==='partition') partition = raw;
      const hits = new Map(Array.from(raw.toString('latin1').matchAll(tag),m=>[m.index,m[0]]));
      if (!hits.size) continue;
      add(stats,'withKeys');
      const ctx = {d,s,r,hits,version:f.version,...matches};
      if (r.kind==='deltas') {
        const parsed = xt.parse(partition,true);
        assert.equal(parsed.error,null);
        changes(ctx,{bytes:partition,parsed},raw);
      } else {
        const parsed = xt.parse(raw,true);
        assert.equal(parsed.error,null);
        owners(ctx,new Map(parsed.nodes.map(n=>[n.index,n])),parsed.nodes,null);
      }
      assert.equal(hits.size,0,d+':'+s.id+':'+r.start);
    }
  }
}
const facesByKey = new Map(), facesByWord = new Map();
const unique = new Set(), aliases = {}, joins = {}, orphanFiles = {};
for (const [d,i,p,stage,a,z,n,j,w,g,t,o,h,v,refs,body] of rows) {
  add(joins,[t,Number(!!v),Number(!!refs.length)].join('/'));
  if (!v && !refs.length) add(orphanFiles,d);
  if (!v || t!==14) continue;
  const id = [d,i,p,stage,h].join('/');
  const key = [d,v[0],v[1]].join('/');
  const word = [d,v[0],v[2]].join('/');
  if (!facesByKey.has(key)) facesByKey.set(key,[]);
  if (!facesByWord.has(word)) facesByWord.set(word,new Set());
  facesByKey.get(key).push([o,h]);
  facesByWord.get(word).add(h);
  add(aliases,id);
  assert(!unique.has(id+'/'+body));
  unique.add(id+'/'+body);
}
checks.faceOccurrences = unique.size;
checks.repeatedAcrossBodies = Object.values(aliases).filter(x=>x>1).length;
checks.faceKeys = facesByKey.size;
checks.sharedWords = [...facesByWord.values()].filter(v=>v.size>1).length;
for (const entries of facesByKey.values()) {
  assert.equal(new Set(entries.map(x=>x[1])).size,1);
  if (entries.length>1) add(checks,'repeatedKeys');
  if (new Set(entries.map(x=>x[0])).size>1) add(checks,'indexChanges');
}
const raw = Buffer.from(JSON.stringify(rows));
fs.writeFileSync(output,zlib.gzipSync(raw));
console.log(JSON.stringify({stats,files:distinct.size,checks,joins,orphanFiles,breakdown,codes,sha256:sha(raw)},null,2));
