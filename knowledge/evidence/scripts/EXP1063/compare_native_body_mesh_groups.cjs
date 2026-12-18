'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const {build}=require(reader+'/src/brep/native'),D=require(reader+'/src/display');
const codec={inflateRaw:zip.inflateRawSync,inflate:zip.inflateSync};
const {hash,ser,filtered,geometric,geometryWithoutIds,meshes}=require('./body_fingerprints.cjs');
const C={};
function count(s){C[s]=(C[s]??0)+1;}
const groups=new Map(),seen=new Set(),records=[];
function scan(raw,h){
 const all=P.streams(raw,codec),N=filtered(all);
 const hist=H.saved(Object.keys(N),k=>N[k]);const code=hist.version??hist.history.at(-1)?.version??0;
 const p=P.extractPrimary(raw,N,codec);
 if(p.candidates.length!==1&&p.chosenBy!=='Header2'){count('ambiguous');return;}
 const c=P.assemble(N,p.name,codec,{});
 if(c.parsed.error){count('bodyError');return;}
 const M=build(c.parsed);
 if(!M.faces.length){count('noNativeFaces');return;}
 const sealed=hash(ser(c.parsed.nodes.map(r=>[r.type,r.index,r.values])));
 const model=hash(ser(M)), geo=hash(ser(geometric(M))),withoutIds=hash(ser(geometryWithoutIds(M)));
 const d=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
 if(!d.faces.length){count('noDisplay');return;}
 const s=meshes(d),row={h,code,nativeFaces:M.faces.length,kind:c.kind, sealed,model,geo,withoutIds,s,
  source:hash(ser(Object.keys(N).sort().map(k=>[k,hash(N[k])]))),bodyFrame:hash(p.inner)};
 records.push(row);
 if(!groups.has(withoutIds))groups.set(withoutIds,[]);
 groups.get(withoutIds).push(row);
}
for(const root of roots)for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,n)),h=hash(raw);
 if(seen.has(h))continue;
 seen.add(h);count('files');
 try{scan(raw,h);}catch(e){count('error');}
}
console.log(JSON.stringify({counts:C,compared:records.length,groups:[...groups.values()].filter(r=>r.length>1)},null,1));
