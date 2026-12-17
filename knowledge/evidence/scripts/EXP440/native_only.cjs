'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const [root,reader,out]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const X=require(path.join(reader,'src/step/export'));
const sha=q=>crypto.createHash('sha256').update(q).digest('hex');
const codec={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};
const objects=[];
for(const f of fs.readdirSync(root).filter(x=>/\.sldprt$/i.test(x)).sort()){
 const raw=fs.readFileSync(path.join(root,f));
 const all=P.streams(raw,codec);
 const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const primary=P.extractPrimary(raw,native,codec);
 if(primary.candidates.length!==1&&primary.chosenBy!=='Header2')throw Error('Ambiguous native selection');
 const cfg=P.assemble(native,primary.name,codec,{});
 if(cfg.parsed.error||!cfg.parsed.nodes.some(n=>n.type===14))throw Error('Native partition does not contain faces');
 const name=f.slice(0,-7),report=X.toSTEP(cfg.parsed,{name});
 fs.writeFileSync(path.join(out,name+'.step'),report.text);
 objects.push([sha(raw),primary.chosenBy,primary.candidates.length,cfg.parsed.nodes.length,
               cfg.parsed.nodes.filter(n=>n.type===14).length,report.report]);
}
console.log(JSON.stringify(objects));
