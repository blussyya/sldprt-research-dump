'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const manifest=JSON.parse(fs.readFileSync(S+'/EXP2082/inventory.json'));
const want=new Map();
for (const role of ['solids','sheets']){
 for(const row of manifest[role]){
   const h=row.fileSHA256,list=want.get(h)??[];
   list.push({role,config:row.config,method:row.wholeProof,body:row.nativeBody,code:row.saveCode});
   want.set(h,list);
 }
}
const out=[];
for(const [group,base] of [['original',ORI],['net',NET]]){
 for(const filename of fs.readdirSync(base,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(filename)||filename.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
    const raw=fs.readFileSync(path.join(base,filename)),h=createHash('sha256').update(raw).digest('hex');
    const records=want.get(h);if(!records)continue;
    want.delete(h);
    const ole=M.isOLE2(raw);
    const locator=ole?O.read(raw).entries.filter(r=>r.type===2):M.readDirectory(raw);
    assert(locator);
    const N=locator.map(r=>String(r.name));
    const named=N.filter(n=>/(?:^|\/)DisplayLists?(?:__ZLB|__Zip)?$/i.test(n));
    const broad=N.filter(n=>n.toLowerCase().includes('displaylist'));
    const cfgDirect=broad.map(n=>/Config-(\d+)-DisplayLists?(?:__ZLB|__Zip)?$/i.exec(n)).filter(Boolean).map(a=>Number(a[1]));
    const partition=N.filter(n=>/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.test(n));
    out.push({h,group,layout:ole?'ole':'modern',
        named:named.length,broad:broad.length,numberedDisplays:[...new Set(cfgDirect)].sort((a,b)=>a-b),
        ordinaryPartitionCount:partition.length,
        roles:records.map(r=>({...r,directConfigDisplayName:cfgDirect.includes(r.config)}))});
 }
}
const excluded=[...want.entries()].map(([h,roles])=>({h,roles})).sort((a,b)=>a.h.localeCompare(b.h));
console.log(JSON.stringify({found:out.sort((a,b)=>a.h.localeCompare(b.h)),excluded}));
