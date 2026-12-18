'use strict';
// EXP-1018. Map OleItems without opening the documents in an application.
const fs = require('node:fs'), path = require('node:path'), zlib = require('node:zlib');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const [reader, original, maps, older, net, output] = process.argv.slice(2).map(x => path.resolve(x));
const ole = require(path.join(reader, 'src/container/ole'));
const {streams} = require(path.join(reader, 'src/parasolid/partition'));
const {saved} = require(path.join(reader, 'src/container/history'));
const magic = Buffer.from('d0cf11e0a1b11ae1', 'hex');
const digest = b => createHash('sha256').update(b).digest('hex');
const u32 = (b, p) => b.readUInt32LE(p), u16 = (b, p) => b.readUInt16LE(p);
const FREE = 0xffffffff, END = 0xfffffffe;
const totals = {}, rows = [], docs = {};
const inc = (o, k, n=1) => o[k] = (o[k] || 0)+n;
const source = {inflate:zlib.inflateSync, inflateRaw:zlib.inflateRawSync};

function chain(head, table, limit) {
  const used = new Set();
  for (let p=head; p!==END; p=table[p]) {
    assert(Number.isInteger(p) && p>=0 && p<limit && p<table.length && !used.has(p));
    used.add(p);
  }
  return [...used];
}

function payloadKind(n) {
  const kinds = {
    'Package':'zipPackage', 'Workbook':'legacyWorkbook', 'WordDocument':'wordDocument',
    '1Table':'wordTable', '\x01Ole10Native':'ole10Native', '\x01Ole':'oleFlags', '\x01CompObj':'compObj',
    '\x02OlePres000':'presentation', '\x05SummaryInformation':'summaryProperties',
    '\x05DocumentSummaryInformation':'documentProperties'
  };
  return kinds[n] || 'other';
}

function preview(raw) {
  assert.equal(u32(raw,0),0xffffffff);
  const format = u32(raw,4);
  assert([3,14].includes(format));
  assert.equal(u32(raw,8),4);
  const [width,height] = [28,32].map(at => raw.readInt32LE(at));
  const size = u32(raw,36), end = 40+size, extra = format===3 ? 18 : 0;
  assert(width>0 && height>0);
  assert.equal(end+extra+8,raw.length);
  assert.equal(u32(raw,end+extra+4),0);
  const tocSignature = u32(raw,end+extra);
  const ranges = [[0,12,'previewTypes'],[12,28,'previewFlags'],[28,36,'previewExtent'],
    [36,40,'previewLength'],[40,end,'embeddedPresentationBytesUnknown']];
  if (extra) ranges.push([end,end+extra,'previewReserved']);
  ranges.push([end+extra,raw.length,'previewToc']);
  return {format,width,height,size,tocSignature,ranges};
}

function nested(b, put) {
  const unit = 2**u16(b,30);
  assert.equal(b.length%unit,0);
  const C = ole.read(b), limit = b.length/unit-1;
  const at = p => (p+1)*unit;
  const words = (q,n) => Array.from({length:n}, (_,i) => u32(b,q+4*i));
  put(0,unit,'cfbHeader');
  const fatIds = words(76,109);
  for (let i=0,p=u32(b,68); i<u32(b,72); i++) {
    put(at(p),unit,'cfbDifat');
    fatIds.push(...words(at(p),unit/4-1));
    p = u32(b,at(p)+unit-4);
  }
  const fat = fatIds.filter(p=>p!==FREE).flatMap(p=>{
    put(at(p),unit,'cfbFat');
    return words(at(p),unit/4);
  });
  for (const p of chain(u32(b,48),fat,limit)) put(at(p),unit,'cfbDirectory');
  const mf = u32(b,64) ? chain(u32(b,60),fat,limit).flatMap(p=>{
    put(at(p),unit,'cfbMiniFat');
    return words(at(p),unit/4);
  }) : [];
  const root = C.entries.find(e=>e.type===5), short = root.size ? chain(root.start,fat,limit) : [];
  const used = new Set(), data = [];
  let presentation = null;
  for (const ent of C.entries.filter(e=>e.type===2)) {
    const raw = Buffer.from(C.stream(ent)), kind = payloadKind(ent.name);
    let range = [[0,raw.length,kind+'BytesUnknown']];
    assert.notEqual(kind,'other');
    if (kind==='zipPackage') assert.equal(u32(raw,0),0x04034b50);
    if (kind==='legacyWorkbook') assert.equal(u32(raw,0),0x00100809);
    if (kind==='wordDocument') assert.equal(u16(raw,0),0xa5ec);
    if (kind==='ole10Native') assert.equal(u32(raw,0),raw.length-4);
    if (kind==='presentation') {
      assert(!presentation);
      presentation = preview(raw);
      range = presentation.ranges;
      delete presentation.ranges;
    }
    if (['zipPackage','legacyWorkbook','wordDocument','ole10Native'].includes(kind)) {
      (docs[kind] ||= new Set()).add(digest(raw));
    }
    data.push([kind,raw.length]);
    const mini = raw.length<4096, step = mini ? 64 : unit;
    let n = 0;
    for (const p of raw.length ? chain(ent.start,mini ? mf : fat,mini ? Math.ceil(root.size/64) : limit) : []) {
      if (mini) {
        assert(!used.has(p));
        used.add(p);
      }
      const a = mini ? at(short[Math.floor(p*64/unit)])+(p*64)%unit : at(p);
      const w = Math.min(step,raw.length-n);
      assert(w>0 && b.subarray(a,a+w).equals(raw.subarray(n,n+w)));
      for (const [x,y,k] of range) {
        const from = Math.max(n,x), to = Math.min(n+w,y);
        if (from<to) put(a+from-n,to-from,k);
      }
      put(a+w,step-w,'cfbStreamSlack');
      n += w;
    }
    assert.equal(n,raw.length);
  }
  for (let p=0; p<limit; p++) if (fat[p]===FREE) put(at(p),unit,'cfbFreeSector');
  for (const [j,p] of short.entries()) {
    for (let k=0; k<unit; k+=64) {
      const id = (j*unit+k)/64;
      if (used.has(id)) continue;
      if (id*64>=root.size) put(at(p)+k,64,'cfbMiniRootSlack');
      else if (mf[id]===FREE) put(at(p)+k,64,'cfbFreeMiniSector');
    }
  }
  return {major:u16(b,26),unit,data,presentation};
}

function parse(b) {
  const ranges = [];
  const put = (a,n,k) => {if(n) ranges.push([a,a+n,k]);};
  const count = u32(b,0);
  put(0,4,'itemCount');
  if (count===0) {
    assert.equal(b.length,4);
    return {count,ranges};
  }
  assert.equal(count,1);
  assert.equal(u16(b,4),0xffff);
  assert.equal(u16(b,6),0);
  const width = u16(b,8), itemClass = b.toString('ascii',10,10+width);
  const prefix = {CRectItem:41,CWordRectItem:45}[itemClass];
  assert(prefix && 10+width===prefix-22);
  assert(b.subarray(prefix,prefix+8).equals(magic));
  const size = u32(b,prefix-4), end = prefix+size;
  assert(size>=512 && end<b.length);
  const C = nested(b.subarray(prefix,end),(a,n,k)=>put(prefix+a,n,k));
  put(4,2,'classDeclarationMarker');
  put(6,2,'classSchemaWord');
  put(8,2,'classNameLength');
  put(10,width,'className');
  put(10+width,18,'wrapperFieldsUnknown');
  put(prefix-4,4,'compoundLength');
  const tail = b.length-end;
  const expected = itemClass==='CWordRectItem' ? 136 : C.data.some(([k])=>k==='ole10Native') ? 222 : 120;
  assert.equal(tail,expected);
  assert.equal(u16(b,end),0x5500);
  const values = Array.from({length:9},(_,i)=>b.readDoubleLE(end+2+8*i));
  assert(values.every(Number.isFinite) && values[2]===0 && values[5]===0 && values[8]===0);
  const signs = [Math.sign(values[3]-values[0]),Math.sign(values[4]-values[1])];
  const extent = values.slice(6,8);
  if (C.presentation) assert(extent.every(v=>Number.isInteger(v) && v>0));
  const matchesPreview = C.presentation ? extent[0]===C.presentation.width && extent[1]===C.presentation.height : null;
  put(end,2,'trailerMarker');
  put(end+2,48,'twoTrailerTriplesUnknown');
  put(end+50,16,matchesPreview ? 'previewExtentCopy' : 'trailerExtentUnknown');
  put(end+66,8,'trailerZeroUnknown');
  put(end+74,tail-74,'trailerFieldsUnknown');
  ranges.sort((x,y)=>x[0]-y[0]);
  assert(ranges.every(([a,z],i)=>a<z && a===(i ? ranges[i-1][1] : 0)));
  assert.equal(ranges.at(-1)[1], b.length);
  return {count,itemClass,prefix,compoundBytes:size,tail,extent,signs,matchesPreview,...C,ranges};
}

function fromMap(b,m,id) {
  const chunks = [];
  for (const [a,z,kind,key,offset] of m.spans) {
    if (key!==id) continue;
    if (kind==='deflate') chunks.push([0,zlib.inflateRawSync(b.subarray(a,z))]);
    else if (kind==='stream' || kind==='miniStream') chunks.push([offset,b.subarray(a,z)]);
  }
  return Buffer.concat(chunks.sort((a,b)=>a[0]-b[0]).map(x=>x[1]));
}

for (const [scope,root] of Object.entries({original,older,net})) {
  const count = totals[scope] = {}, seen = new Set();
  for (const rel of fs.readdirSync(root,{recursive:true}).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const b = fs.readFileSync(path.join(root,rel)), file = digest(b);
    if (seen.has(file)) continue;
    seen.add(file);
    inc(count,'parts');
    const index = streams(b,source), save = saved(Object.keys(index),k=>index[k]);
    const code = save.version ?? save.history.at(-1)?.version ?? null;
    for (const [key,v] of Object.entries(index)) {
      if (key.split('/').at(-1)!=='OleItems') continue;
      const data = Buffer.from(v), r = parse(data);
      let stream = null;
      if (scope==='original') {
        const m = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,file+'.json.gz'))));
        const matches = m.streams.filter(s=>s.name===key && s.type==='OleItems');
        assert.equal(matches.length,1);
        stream = matches[0].id;
        assert(data.equals(fromMap(b,m,stream)));
      }
      inc(count,'streams');
      inc(count,'bytes',data.length);
      inc(count,r.count ? 'embedded' : 'empty');
      if (r.count) {
        for (const step of [-1,1]) {
          const a = Buffer.from(data);
          a.writeUInt32LE(r.compoundBytes+step,r.prefix-4);
          assert.throws(()=>parse(a));
          const d = Buffer.from(data);
          d.writeUInt16LE(r.itemClass.length+step,8);
          assert.throws(()=>parse(d));
          inc(count,'controlRejections',2);
        }
        if (r.presentation) inc(count,r.matchesPreview ? 'matchingPreviewExtent' : 'differentPreviewExtent');
      }
      rows.push({scope,file,stream,code,bytes:data.length,...r});
    }
  }
}
rows.sort((a,b)=>a.scope.localeCompare(b.scope) || a.file.localeCompare(b.file));
const summary = {totals,distinctPayloads:Object.fromEntries(Object.entries(docs).map(([k,v])=>[k,v.size]))};
fs.writeFileSync(output,JSON.stringify({summary,rows})+'\n');
console.log(JSON.stringify(summary,null,2));
