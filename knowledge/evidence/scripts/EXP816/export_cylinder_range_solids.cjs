'use strict';

// EXP-816. Export only the native solids used by the circle-grid checks.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [out,reader,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const R=require(p.join(reader,'src/parasolid/partition'));
const S=require(p.join(reader,'src/step/export'));
const raw0=p.resolve(__dirname,'../EXP441');
const data=new Map();
for(const n of ['legacy','modern']){
 for(const v of JSON.parse(z.gunzipSync(fs.readFileSync(p.join(raw0,n+'-ranges.json.gz'))))){
  const list=data.get(v[0])??[];
  list.push(v);data.set(v[0],list);
 }
}
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
for(const root of roots)for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!data.size||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),d=createHash('sha256').update(raw).digest('hex');
 if(!data.has(d))continue;
 data.delete(d);
 const all=R.streams(raw,codec);
 const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 let state=null,err=null;
 try{
  const P=R.extractPrimary(raw,native,codec);
  if(P.candidates.length>1&&P.chosenBy!=='Header2')throw Error('ambiguous partition');
  const T=R.assemble(native,P.name,codec,{});
  const G=S.toSTEP(T.parsed,{name:d.slice(0,8)});
  fs.writeFileSync(p.join(out,d+'.step'),G.text);
  state=P.chosenBy;
 }catch(e){err=e.message.split('\n')[0];}
 console.log(JSON.stringify({d,state,error:err}));
}
if(data.size)throw Error('missing requested hashes: '+[...data.keys()].map(s=>s.slice(0,8)).join(', '));
