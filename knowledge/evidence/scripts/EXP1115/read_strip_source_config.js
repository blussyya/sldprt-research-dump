'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,report,...roots]=process.argv.slice(2).map(q=>p.resolve(q));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},W=new Map(),out=[];
for(const r of JSON.parse(fs.readFileSync(report)).rows){
 if(r.extras.some(Boolean)||r.strips.length!==1)continue;
 const f=r.strips[0].model[0],mode=r.sameSense?f[1]===1:f[2]===0;
 if(!W.has(r.file))W.set(r.file,new Set());
 W.get(r.file).add(mode);
}
for(const root of roots)for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel))continue;
 const raw=fs.readFileSync(p.join(root,rel)),key=createHash('sha256').update(raw).digest('hex');
 if(!W.has(key))continue;
 const modes=[...W.get(key)];W.delete(key);
 const A=P.streams(raw,codec);
 const S=Object.fromEntries(Object.entries(A).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const H0=H.saved(Object.keys(S),k=>S[k]);
 const plan=P.extractPrimary(raw,S,codec),M=P.assemble(S,plan.name,codec,{}).parsed;
 const h=M.header?.schema??null;
 const model=h?Number(h.split('_')[1]):null,writer=h?Number(h.split('_')[2]):null;
 const created=H0.history.find(x=>x.created)??null,first=H0.history[0]??null,last=H0.history.at(-1)??null;
 const meta=o=>o?{version:o.version,date:o.date}:null;
 out.push({file:key,mode:modes[0],consistent:modes.length===1,code:H0.version??last?.version??null,
           config:plan.name.match(/Config-(\d+)/)?.[1]??null,schema:h,model,writer,created:meta(created),first:meta(first),last:meta(last),
           minimum:H0.history.length?Math.min(...H0.history.map(v=>v.version)):null});
}
if(W.size)throw Error('missing checked file');
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)),null,1));
