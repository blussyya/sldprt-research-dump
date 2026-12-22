'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,census,...roots]=process.argv.slice(2);
const L=require(path.resolve(S,'EXP1284/native_selection.cjs')).library(R,S);
const scope=JSON.parse(fs.readFileSync(census)).rows;
const rx=/^(?:Contents\/)?(?:CMgr|CMgrHdr2)$/i;
const hash=b=>createHash('sha256').update(b).digest('hex');
for(const root of roots){
 const wanted=new Map(scope.filter(q=>q.group===root.split('/').at(-1).replace(/^parts$/,'net').replace(/^research$/,'original')).map(q=>[q.h,q]));
 for(const p of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(p)||p.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,p)),h=hash(raw),q=wanted.get(h);
  if(!q)continue;
  wanted.delete(h);
  const A=L.archive(raw);assert(A);assert.equal(A.code,q.code);
  const selected=A.names.flatMap((n,i)=>{
   if(!rx.test(n))return [];
   return [[i,n.split('/').at(-1).toLowerCase(),A.read(n).toString('base64')]];
  });
  console.log(JSON.stringify([h,selected]));
 }
 assert.equal(wanted.size,0);
}
