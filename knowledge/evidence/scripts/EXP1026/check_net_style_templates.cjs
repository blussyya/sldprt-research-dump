'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams}=require(reader+'/src/parasolid/partition'),{saved}=require(reader+'/src/container/history');
const base=JSON.parse(fs.readFileSync(p.join(__dirname,'templates.json')));
const REL=Buffer.from('ffff01000a006d6f52656c4d67725f63','hex');
const ENV=Buffer.from('ffff01000d006d6f456e76466f6c6465725f63','hex');
const MARK=Buffer.from('fffeff','hex'),BASIS=Buffer.alloc(32);
BASIS.writeDoubleLE(1,0);BASIS.writeDoubleLE(1,24);
const n={},seen=new Set(),summary={};
const sha=b=>createHash('sha256').update(b).digest('hex');
const inc=(o,k)=>o[k]=(o[k]??0)+1;
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),id=sha(raw);
 if(seen.has(id))continue;
 seen.add(id);inc(summary,'parts');
 const S=streams(raw,{inflateRaw:z.inflateRawSync,inflate:z.inflateSync});
 const history=saved(Object.keys(S),k=>S[k]),code=history.version??history.history.at(-1)?.version??0;
 const width=code>=17000?68:64;
 for(const [key,ary]of Object.entries(S)){
  if(!/^Config-\d+$/.test(key.split('/').at(-1)))continue;
  const b=Buffer.from(ary),a=b.indexOf(REL),q=b.indexOf(ENV,a+REL.length);
  if(a<0||q<0)continue;
  inc(summary,'checkedConfigStreams');
  const F=[];
  for(let at=b.indexOf(MARK,a+REL.length);at>=0&&at<q;at=b.indexOf(MARK,at+3)){
   const len=b[at+3],end=at+4+len*2;
   if(!len||len===255||end+width>q||!b.subarray(end+32,end+64).equals(BASIS))continue;
   const name=b.toString('utf16le',at+4,end);
   if(!name.length||/[\p{C}\p{Zl}\p{Zp}]/u.test(name))continue;
   const h=b.readDoubleLE(end);
   if(h===-1||h>=1e-7&&h<=1)F.push([at,end+width]);
  }
  for(let i=0;i+1<F.length;i++){
   const a=F[i][1],b0=F[i+1][0],w=b0-a;
   if(!(w in base))continue;
   const r=n[w]??={};
   inc(r,'candidates');
   if(sha(b.subarray(a,b0))===base[w][3])inc(r,'exact');
   for(const step of [-2,2])if(sha(b.subarray(a+step,b0+step))===base[w][3])inc(r,'shift'+step);
  }
 }
}
console.log(JSON.stringify({summary,counts:n},null,1));
