'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const [root,reader,out,part,parts]=process.argv.slice(2);
const P=require(path.join(path.resolve(reader),'src/parasolid/partition'));
const X=require(path.join(path.resolve(reader),'src/step/export'));
const sha=q=>crypto.createHash('sha256').update(q).digest('hex');
const codec={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};
function errTag(e){
 const m=String(e?.message??'Unknown');
 const matches=m.match(/^[^:\n]{1,110}/);
 return (matches?matches[0]:e?.name??'Error').replace(/[^a-zA-Z0-9., /_-]/g,'').replace(/-?\d+/g,'#');
}
for(const [i,f] of fs.readdirSync(path.resolve(root,'parts')).filter(x=>/\.sldprt$/i.test(x)).sort().entries()){
 if(i%Number(parts)!==Number(part))continue;
 const raw=fs.readFileSync(path.resolve(root,'parts',f));
 const info={id:f.slice(0,-7),sha:sha(raw)};
 let stage='streams';
 try{
  const all=P.streams(raw,codec);
  const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  info.dropped=Object.keys(all).length-Object.keys(native).length;
  stage='primary';
  const primary=P.extractPrimary(raw,native,codec);
  info.chosenBy=primary.chosenBy;info.candidates=primary.candidates.length;
  if(primary.candidates.length!==1&&primary.chosenBy!=='Header2')throw Error('Ambiguous native selection');
  stage='assemble';
  const cfg=P.assemble(native,primary.name,codec,{});
  info.schema=cfg.parsed.header.schema;
  info.nodes=cfg.parsed.nodes.length;
  info.faces=cfg.parsed.nodes.filter(n=>n.type===14).length;
  if(cfg.parsed.error)throw Error('Native partition parser reported an error');
  if(!info.faces)throw Error('Native partition does not contain faces');
  stage='writeSTEP';
  const report=X.toSTEP(cfg.parsed,{name:'part'});
  if(!report.text||!report.text.includes('END-ISO-10303-21'))throw Error('STEP export incomplete');
  fs.writeFileSync(path.resolve(out,info.id+'.step'),report.text);
  info.report=report.report;
  info.ok=true;
 }catch(e){info.ok=false;info.at=stage;info.reason=errTag(e);}
 console.log(JSON.stringify(info));
}
