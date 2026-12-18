'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(x=>p.resolve(x));
const archive=p.resolve(__dirname,'../EXP079');
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {Reader,READ}=require(p.join(archive,'archive.js'));
require(p.join(archive,'config0.js'));
const C={},by={},out=[],seen=new Set(),inc=(obj,k,n=1)=>obj[k]=(obj[k]??0)+n;
const decl=n=>Buffer.concat([Buffer.from([255,255,1,0,n.length,0]),Buffer.from(n)]);
function nextObjectTag(buf,name){
 const D=decl(name),j=buf.indexOf(D);
 if(j<0||j+D.length+2>buf.length)return null;
 const t=buf.readUInt16LE(j+D.length);
 return t>0x8000&&t<0xffff?t&0x7fff:null;
}
function replay(q,start,c,node,comp,expect){
 const r=new Reader(q,start,{});r.legacy=false;r.saveCode=c;let err=null;
 try{r.object('part');}catch(e){err=e.message.replace(/ at [0-9]+.*/,'');}
 return [r.p,r.next,err,
         r.classes.get(node)?.name==='moNodeName_c',
         r.classes.get(comp)?.name==='moUnitComponent_c',
         !err&&r.p===q.length&&r.next===expect];
}
for(const g of ['test files original','test files new','test files online']){
 const dir=p.join(root,g);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,f)),sig=createHash('sha256').update(raw).digest('hex');
  if(seen.has(sig))continue;seen.add(sig);
  const path=p.join(maps,sig+'.json.gz');if(!fs.existsSync(path))continue;
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(path))),all=P.streams(raw), c=M.version;
  for(const s of M.streams){
   if(s.type!=='Config-N-ResolvedFeatures')continue;
   const cn=s.name.replace(/-ResolvedFeatures$/,'');
   if(!all[cn]||!all[s.name])continue;
   const q=Buffer.from(all[cn]),b=Buffer.from(all[s.name]);
   if(!q.subarray(0,14).equals(decl('moPart_c'))||b.length<6||b.readUInt16LE(2)===65535)continue;
   const node=nextObjectTag(b,'moCommentsFolder_c'), comp=nextObjectTag(b,'moCompFeature_c');
   if(node===null||comp===null||node<3||node>18)continue;
   const expect=b.readUInt32LE(0),derived=node-2;
   const base=replay(q,2,c,node,comp,expect), next=replay(q,derived,c,node,comp,expect);
   for(const cnt of [C,by[c]??={}]) {
    inc(cnt,'tested');inc(cnt,'start'+derived);inc(cnt,'independentComponentWitness',Number(next[4]));
    inc(cnt,'derivedFullExact',Number(next[5]));inc(cnt,'fixedFullExact',Number(base[5]));
    inc(cnt,'derivedReadsLater',Number(next[0]>base[0]));
    inc(cnt,'derivedReadsEarlier',Number(next[0]<base[0]));
   }
   out.push([sig.slice(0,8),s.id,c,expect,derived,node,comp,base,next]);
  }
 }
}
console.log(JSON.stringify({counts:C,by,rows:out.sort()},null,2));
