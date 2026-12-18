'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,report]=process.argv.slice(2).map(v=>p.resolve(v));
const P=require(p.join(reader,'src/parasolid/partition')),{build}=require(p.join(reader,'src/brep/native'));
const wants=new Map(JSON.parse(fs.readFileSync(report)).rows.map(q=>[q.file,q]));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const hash=q=>createHash('sha256').update(q).digest('hex');
const ser=v=>JSON.stringify(v,(_,q)=>q instanceof Map?[...q]:typeof q==='bigint'?q.toString():Object.is(q,-0)?'negative-zero':q);
function read(raw,streams){
 const primary=P.extractPrimary(raw,streams,codec);
 if(primary.candidates.length!==1&&primary.chosenBy!=='Header2')throw Error('ambiguous native partition');
 const c=P.assemble(streams,primary.name,codec,{});
 if(c.parsed.error)throw Error('unread native state');
 const M=build(c.parsed);
 return {config:primary.name.replace(/^Contents\//,''),
         native:hash(ser(M)),nodeCount:c.parsed.nodes.length,bodies:M.bodies.length,faces:M.faces.length};
}
const rows=[];
for(const group of ['new','online','original']){
 const dir=p.join(root,'test files '+group);
 if(!fs.existsSync(dir))continue;
 for(const n of fs.readdirSync(dir,{recursive:true})){
  if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,n)),h=hash(raw),q=wants.get(h);
  if(!q)continue;
  wants.delete(h);
  const out={file:h,code:q.code,version:q.headerVersion,stream:q.stream};
  try{
   const all=P.streams(raw,codec),
      other=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:^|\/)GSSLMachineWorks$/.test(k)));
   out.removed=Object.keys(all).length-Object.keys(other).length;
   if(out.removed!==1)throw Error('wrong machine metadata stream count');
   const both=Object.fromEntries(Object.entries(other).filter(([k])=>!/(?:^|\/)GSSLCAMWorksPDM$/.test(k)));
   out.pairedRemoved=Object.keys(all).length-Object.keys(both).length;
   if(out.pairedRemoved!==2)throw Error('missing paired CAM metadata stream');
   const a=read(raw,all),b=read(raw,other),c=read(raw,both);
   out.sameWithoutPair=ser(a)===ser(c);
   out.same=ser(a)===ser(b);
   out.nativeFaces=a.faces;out.bodies=a.bodies;out.nodeCount=a.nodeCount;
  }catch(e){out.error=String(e.message).split('\n')[0].replace(/\d+/g,'#');}
  rows.push(out);
 }
}
if(wants.size)throw Error('missing files');
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)),null,2));
