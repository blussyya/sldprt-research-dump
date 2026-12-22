'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,P]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const read=p=>JSON.parse(fs.readFileSync(S+'/'+p));
const exp=read('EXP2173/proof.json'),manifest=read('EXP1875/manifest.json');
const wanted=new Map(exp.excluded.map(r=>[r.h,r.roles]));
const rawDir=path.join(P,'LICENSE');
const digest=b=>createHash('sha256').update(b).digest('hex');
const license=digest(fs.readFileSync(rawDir));
assert.equal(wanted.size,2);
const recovered=[];
for(const f of fs.readdirSync(P).sort()){
  if(!/\.sldprt$/i.test(f))continue;
  const raw=fs.readFileSync(path.join(P,f)),h=digest(raw);
  const m=manifest.find(x=>x.sha256===h),roles=wanted.get(h);
  assert(m&&roles&&raw.length===m.bytes&&m.license==='MIT'&&m.licenseSHA256===license);
  wanted.delete(h);
  const ole=M.isOLE2(raw),loc=ole?O.read(raw).entries.filter(x=>x.type===2):M.readDirectory(raw);
  assert(loc);
  const names=loc.map(x=>String(x.name)),named=names.filter(n=>/(?:^|\/)DisplayLists?(?:__ZLB|__Zip)?$/i.test(n));
  const broad=names.filter(n=>n.toLowerCase().includes('displaylist'));
  const cfgDirect=broad.map(n=>/Config-(\d+)-DisplayLists?(?:__ZLB|__Zip)?$/i.exec(n)).filter(Boolean).map(a=>+a[1]);
  const native=names.filter(n=>/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.test(n));
  recovered.push({h,layout:ole?'ole':'modern',knownDisplayNames:named.length,broadDisplayNames:broad.length,
    numberedDisplayNames:[...new Set(cfgDirect)].sort((a,b)=>a-b),ordinaryPartitionCount:native.length,roles});
}
assert(!wanted.size&&recovered.length===2);
const counts={previouslyLocatedFiles:exp.found.length,recoveredFiles:recovered.length};
counts.allLocatedFiles=counts.previouslyLocatedFiles+counts.recoveredFiles;
counts.noKnownNamedDisplayWholeSolids=[
  ...exp.found.filter(r=>!r.named&&!r.broad&&r.roles.some(t=>t.role==='solids')).map(r=>r.h),
  ...recovered.filter(r=>!r.knownDisplayNames&&!r.broadDisplayNames&&r.roles.some(t=>t.role==='solids')).map(r=>r.h)
].sort();
console.log(JSON.stringify({counts,recovered:recovered.sort((a,b)=>a.h.localeCompare(b.h))}));
