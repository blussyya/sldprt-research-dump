'use strict';
// EXP-628. Match short class tags to objects read using the archive's own class table.
const fs = require('node:fs');
const p = require('node:path');
const z = require('node:zlib');
const crypto = require('node:crypto');
const [root,maps,targets,source,output] = process.argv.slice(2).map(x=>p.resolve(x));
const {Reader} = require('../EXP079/archive.js');
require('../EXP079/classes.js');
const {readConfig0} = require('../EXP079/config0.js');
const {streams} = require(p.join(source,'src/parasolid/partition.js'));
const focus = new Map(), counts = {}, classes = {}, rows = [];
for(const [d,i,h] of JSON.parse(fs.readFileSync(targets,'utf8'))){
  if(!focus.has(d)) focus.set(d,new Map());
  focus.get(d).set(i,new Map(h));
}
const add = (k,n=1)=>counts[k]=(counts[k]??0)+n;
const seen = new Set(), verified = new Set();

function preloaded(b){
  const pre = {};
  for(const [name,role] of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
    const at = b.indexOf(name);
    if(at<0 || at+name.length+2>b.length) continue;
    const tag = b.readUInt16LE(at+name.length);
    if(tag&0x8000) pre[tag&0x7fff] = role;
  }
  return pre;
}

for(const folder of ['test files new','test files online','test files original']){
  const base = p.join(root,folder);
  for(const file of fs.readdirSync(base,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(file) || file.split(p.sep).includes('not-a-part')) continue;
    const input = fs.readFileSync(p.join(base,file));
    const sha = crypto.createHash('sha256').update(input).digest('hex');
    if(seen.has(sha) || !focus.has(sha)) continue;
    seen.add(sha);
    const map = JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
    const raw = streams(input);
    for(const s of map.streams){
      const wanted = focus.get(sha).get(s.id);
      if(s.type!=='Config-N-ResolvedFeatures' || !wanted) continue;
      const b = Buffer.from(raw[s.name]);
      if(b.length<4 || Number.isInteger(s.n)&&s.n!==b.length) continue;
      const legacy = b.readUInt16LE(2)===0xffff;
      let r;
      try{
        const c0 = raw[s.name.replace(/-ResolvedFeatures$/,'')];
        const v = legacy&&c0 ? readConfig0(Buffer.from(c0)) : null;
        if(legacy && (!v || !v.end)) continue;
        r = new Reader(b,legacy?v.next:b.readUInt32LE(0),preloaded(b));
        r.legacy = legacy;
        r.p = legacy?0:4;
        const nodeCount = r.count();
        for(let j=0;j<nodeCount;j++) r.object('top');
        add('topLevelObjectsRead');
        if(r.p===b.length) add('readerReachedStreamEnd');
      }catch(e){add('readerStopped');}
      if(!r) continue;
      const objects = new Map([...r.objects.values()].map(v=>[v.at,v]));
      let agree = 0, disagree = 0;
      for(const [a,id] of wanted){
        const n = objects.get(a);
        if(n?.end&&n.id===id) agree++;
        if(n?.end&&n.id!==undefined&&n.id!==id) disagree++;
      }
      add('indexedNodesAgree',agree);
      add('indexedNodesDisagree',disagree);
      if(!agree || disagree) continue;
      add('checkedArchivePrefixes');
      for(const [q,id] of wanted){
        const a = q-2;
        if(a<0) continue;
        const tag = b.readUInt16LE(a), v = objects.get(a);
        if(tag<0x8000 || tag===65535 || !v?.end || v.node?.at!==q || v.node?.id!==id) continue;
        const c = r.classes.get(tag&0x7fff);
        if(!c || c.name!==v.class) continue;
        add('typedShortFeatureObjects');
        classes[c.name]=(classes[c.name]??0)+1;
        for(const h of [-2,2]){
          const shifted = objects.get(a+h);
          if(shifted?.node?.id===id && shifted?.node?.at===q) add('shiftedTypedObject');
        }
        verified.add(sha);
        rows.push([sha.slice(0,8),s.id,a,a+2,c.name]);
      }
    }
  }
}
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]);
const body = JSON.stringify(rows)+'\n';
if(output) fs.writeFileSync(output,z.gzipSync(body));
counts.verifiedFiles = verified.size;
const rangesSHA256=crypto.createHash('sha256').update(body).digest('hex');
console.log(JSON.stringify({counts,classes,rangesSHA256},null,2));
