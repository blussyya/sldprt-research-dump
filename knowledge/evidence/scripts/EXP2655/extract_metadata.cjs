'use strict';
const fs=require('node:fs'),crypto=require('node:crypto'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const payload=JSON.parse(fs.readFileSync(0,'utf8'));
function moduleFromText(source){
 const m={exports:{}};new Function('module','exports','require',source)(m,m.exports,()=>{throw Error('unexpected dependency')});return m.exports;
}
const Z=moduleFromText(payload.reader.modern),O=moduleFromText(payload.reader.ole),H=moduleFromText(payload.reader.history);
const b=Buffer.from(payload.fixture.b64,'base64'),hash=crypto.createHash('sha256').update(b).digest('hex');
const blob=crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
assert.equal(blob,payload.fixture.blob);
assert.equal(hash,payload.fixture.sha256);
const o=Z.isOLE2(b)?O.read(b):null;
const all=o?o.entries:Z.readDirectory(b),names=all.map(x=>x.name);
assert(all&&Array.isArray(all));
const allowed=new Set(['Biography','History','Header2']);
let named=new Map();
for(const e of all){
 const n=e.name.split('/').at(-1);
 if(allowed.has(n)&&(!o||e.type===2)){assert(!named.has(n));named.set(n,e);}
}
function read(e){
 assert(e&&Array.from(named.values()).includes(e));
 if(o)return Buffer.from(o.stream(e));
 const raw=zlib.inflateRawSync(b.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
 assert.equal(raw.length,e.size);assert.equal(Z.crc32(raw),e.crc);return raw;
}
const streams=Array.from(named.entries()).map(([n,e])=>{let v=read(e);return [n,all.indexOf(e),v.length,crypto.createHash('sha256').update(v).digest('hex'),v.toString('base64')];});
const v=H.saved(names,n=>{let e=named.get('History');assert(e&&e.name===n);return read(e);});
let h=v.history.map(x=>[x.version,x.date?x.date.year*1000+x.date.day:null,Boolean(x.created),x.time]);
assert(!v.error&&h.length);
process.stdout.write(JSON.stringify({file:hash,bytes:b.length,blob,version:v.version??h.at(-1)[0],history:h,container:o?'OLE':'modern',streams}));
