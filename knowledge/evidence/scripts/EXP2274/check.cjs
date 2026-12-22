'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const wanted=new Map();
const add=(h,saveCode,config,sourceRole)=>{assert(!wanted.has(h));wanted.set(h,{saveCode,config,sourceRole});};
const read=p=>JSON.parse(fs.readFileSync(S+'/'+p));
for(const q of read('EXP2265/proof.json').sources)
  if(q.positiveLocalUses.length)add(q.h,18000,q.config,'bothCheckedLateTrimLayouts');
for(const q of read('EXP2255/proof.json'))
  if(q.code===629)add(q.h,629,null,'namedRootWithLiteralGeometryConflicts');
const legacy=read('EXP2267/proof.json');
const old=new Set();
for(const q of (Array.isArray(legacy)?legacy:legacy.results??legacy.rows??[])){
  const h=Array.isArray(q)?q[0]:(q.h??q.hash);
  if(h)old.add(h);
}
assert.equal(old.size,2);
for(const h of old)add(h,3400,0,'checkedLegacyMixedFinPairs');
const digest=b=>createHash('sha256').update(b).digest('hex');
const rows=[];
for(const [group,base] of [['original',ORI],['net',NET]]){
 for(const file of fs.readdirSync(base,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
    const raw=fs.readFileSync(path.join(base,file)),h=digest(raw),q=wanted.get(h);
    if(!q)continue;
    wanted.delete(h);
    const ole=M.isOLE2(raw), a=ole?O.read(raw).entries.filter(x=>x.type===2):M.readDirectory(raw);
    assert(a);
    const names=a.map(e=>String(e.name));
    const display=names.filter(n=>/(?:^|\/)DisplayLists?(?:__ZLB|__Zip)?$/i.test(n));
    const broad=names.filter(n=>n.toLowerCase().includes('displaylist'));
    const native=names.filter(n=>/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.test(n));
    const numbered=broad.flatMap(n=>{const x=/Config-(\d+)-DisplayLists?(?:__ZLB|__Zip)?$/i.exec(n);return x?[+x[1]]:[];});
    if(q.config===null)assert(names.includes('Default')&&native.length===0);
    else assert(native.filter(n=>Number(/Config-(\d+)-Partition$/i.exec(n)?.[1]??0)===q.config).length===1);
    rows.push({h,group,...q,layout:ole?'ole':'modern',namedDisplayEntries:display.length,broadDisplayEntries:broad.length,
         numberedDisplayConfigIDs:[...new Set(numbered)].sort((x,y)=>x-y),ordinaryPartitions:native.length});
 }
}
assert(wanted.size===0&&rows.length===5);
console.log(JSON.stringify(rows.sort((a,b)=>a.saveCode-b.saveCode||a.h.localeCompare(b.h))));
