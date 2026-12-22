'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt'),H=require(R+'/src/container/history');
const h=process.argv[5];
const sha=b=>createHash('sha256').update(b).digest('hex');
const candidates=fs.readdirSync(ROOT,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)&&!x.split(path.sep).includes('not-a-part'));
const f=candidates.find(x=>sha(fs.readFileSync(path.join(ROOT,x)))===h);assert(f);
const raw=fs.readFileSync(path.join(ROOT,f)),o=Z.isOLE2(raw)?O.read(raw):null,d=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);
const safe=/^(?:(?:Contents\/|swXmlContents\/)?(?:CMgr|CMgrHdr2|Header2|Default|Config-\d+-(?:ModelHeader|Partition|Body))|(?:_MO_VERSION_\d+\/)?History)$/i;
function read(e){
 assert(e&&safe.test(e.name));
 const b=o?Buffer.from(o.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize));
 assert.equal(b.length,e.size);if(!o)assert.equal(Z.crc32(b),e.crc);return b;
}
const history=H.saved(d.map(e=>e.name),n=>read(d.find(e=>e.name===n)));
let rows=[],headers=[];
for(const [i,e]of d.entries()){
 if(!safe.test(e.name)||/(?:^|\/)History$/i.test(e.name))continue;
 const m=/(?:^|\/)Config-(\d+)-Partition$/i.exec(e.name);
 if(/^(?:Default|Config-0-Body)$/i.test(e.name)){
  const v=P.legacyBody({[e.name]:read(e)});assert(v);
  const b=Buffer.from(v.inner),g=X.parse(b,true);assert(g.terminated&&g.consumed===g.total);
  rows.push(['legacy',i,sha(b),g.nodes.filter(n=>n.type===12).map(x=>[x.index,x.values.body_type]),g.nodes.filter(n=>n.type===14).length]);continue;
 }
 if(!m){headers.push([i,e.name.split('/').at(-1),read(e).toString('base64')]);continue;}
 const p=P.sections(read(e),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 if(p.error||p.out[0]?.kind!=='partition'){rows.push([+m[1],i,'no leading ordinary native partition',p.out.map(x=>x.kind)]);continue;}
 const b=Buffer.from(p.out[0].body),g=X.parse(b,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
 const N=new Map(g.nodes.map(n=>[n.index,n])),bodies=[];
 for(const n of g.nodes.filter(n=>n.type===12)){
  const attrs={}; for(const a of g.nodes){
   if(a.type!==81||a.values.owner!==n.index)continue;
   const def=N.get(a.values.definition),id=N.get(def?.values.identifier),key=id?.values.string;
   if(def?.type!==80||id?.type!==79||!['BODY_IN_LIGHTWEIGHT_PERM','ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
   const vals=(a.values.fields??[]).map(k=>N.get(k)).filter(x=>x?.type===82);
   assert.equal(vals.length,1);const v=vals[0],slot=g.spans.find(x=>x.node===v.index&&x.label==='INT_VALUES.values');
   assert(v.values.values.length===1&&slot.end-slot.start===4&&v.values.values[0]===b.readInt32BE(slot.start));
   (attrs[key]??=[]).push([slot.start,v.values.values[0]]);
  }
  bodies.push([n.index,n.values.body_type,attrs]);
 }
 rows.push([+m[1],i,sha(b),bodies,g.nodes.filter(n=>n.type===14).length]);
}

console.log(JSON.stringify({h,code:history.version??history.history.at(-1)?.version,history:history.history.map(x=>x.version),headers,rows}));
