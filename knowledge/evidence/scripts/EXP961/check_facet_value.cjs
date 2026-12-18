'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const seen=new Map(),key='MaxFacetDevTarget',needle=Buffer.concat([Buffer.from([255,254,255,key.length]),Buffer.from(key,'utf16le')]);
const cases=JSON.parse(fs.readFileSync(report)).cases;
for(const q of cases){
 if(!seen.has(q.file))seen.set(q.file,[]);
 seen.get(q.file).push(q);
}
const rows=[];
for(const n of fs.readdirSync(root).filter(v=>/\.sldprt$/i.test(v)).sort()){
 const b=fs.readFileSync(p.join(root,n)),id=createHash('sha256').update(b).digest('hex'),Q=seen.get(id);
 if(!Q)continue;
 seen.delete(id);
 const all=P.streams(b,codec),N=Object.keys(all).find(k=>/(?:^|\/)GSSLMachineWorks$/.test(k));
 if(!N)continue;
 const v=Buffer.from(all[N]),o=v.indexOf(needle);
 if(o<2||v.indexOf(needle,o+1)>=0||v.readUInt16LE(o-2)!==0x8005)continue;
 const atol=v.readDoubleLE(o+needle.length);
 if(!Number.isFinite(atol)||atol<=0)continue;
 for(const q of Q){
  const J=q.displayMatches[0].rings,r=Math.max(...J.map(x=>x.radius)),n=J[0].sectors;
  const interval=[n,n-1].map(k=>r*(1-Math.cos(Math.PI/k)));
  const absolute=[1,.001,.0254].map(s=>interval[0]<=s*atol&&s*atol<interval[1]);
  rows.push({file:id,code:q.code,face:q.face,n,facetValue:atol,noFloorScaleHits:absolute});
 }
}
if(seen.size)throw Error('some checked files missing');
console.log(JSON.stringify(rows,null,2));
