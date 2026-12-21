'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
const [reader,scripts,original,net,managerOrig,managerNet]=process.argv.slice(2);
const evidence=JSON.parse(fs.readFileSync(0));
const L=require(path.resolve(scripts,'EXP1284/native_selection.cjs')).library(reader,scripts);
const O=require(path.resolve(reader,'src/container/ole'));
const M=require(path.resolve(reader,'src/container/modern'));
const zip=require('node:zlib');
const marker=Buffer.concat([Buffer.from('ffff01001600','hex'),Buffer.from('moPrtExplViewManager_c')]);
const scope=new Map();
for(const [group,input]of [['original',managerOrig],['net',managerNet]]){
 for(const row of JSON.parse(fs.readFileSync(input)).rows){
  const k=group+':'+row[0]; if(!scope.has(k))scope.set(k,[]);
  scope.get(k).push(row);
 }
}
const records=new Map(evidence.rows.map(r=>[r.group+':'+r.h,r]));
const out=[];
for(const [group,root]of [['original',original],['net',net]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),key=group+':'+h,ms=scope.get(key);
 if(!ms)continue;
 scope.delete(key);
 const q=records.get(key);
 const A=L.archive(raw);
 const ole=M.isOLE2(raw)?O.read(raw):null;
 const entries=ole?ole.entries:M.readDirectory(raw);
 const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
 const nativeNames={...A,names:A.names.filter(n=>safe.test(n)),read(n){assert(safe.test(n));return A.read(n)}};
 const cache=new Map();
 for(const [id,s,saveCode,start,end,...rest] of ms){
  assert.equal(id,h);
  const e=entries[s];
  assert(e&&/(?:^|\/)Config-\d+$/.test(e.name));
  const cfg=Number(e.name.match(/Config-(\d+)$/)[1]);
  const st=ole?Buffer.from(ole.stream(e)):zip.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:128*1024*1024});
  if(!ole){assert.equal(st.length,e.size);assert.equal(M.crc32(st),e.crc);}
  const tail=st.subarray(start,end);
  assert.equal(tail.length,231);assert.equal(end,st.length);assert(tail.subarray(0,28).equals(marker));
  assert.equal(hash(tail),rest.at(-2));
  const value=tail.readUInt32LE(165),matches=[],shifts=[],descriptionMatches=[],counts={};
  const add=k=>{counts[k]=(counts[k]??0)+1};
  if(!cache.has(cfg))cache.set(cfg,L.sourceRows(nativeNames,{ids:[cfg]},false).get(cfg));
  const section=cache.get(cfg);
  for(const [kind,frames] of [['primary',section.primary],['local',section.local]]){
   for(const f of frames){
    if(f.notReadable){add(kind+'Unreadable');continue;}
    add(kind+'Headers');
    const p=f.parsed;
    assert(!p.error&&p.terminated&&p.consumed===p.total);
    const named=p.spans.filter(x=>x.label==='schema_name');
    assert.equal(named.length,1);assert.equal(named[0].value,p.header.schema);
    const dp=p.spans.filter(x=>x.label==='description');
    assert.equal(dp.length,1);assert.equal(dp[0].value,p.header.description);
    const descTokens=Array.from(p.header.description.matchAll(/(?<![0-9])[0-9]{5,8}(?![0-9])/g),
      x=>Number(x[0]));
    if(descTokens.includes(value))descriptionMatches.push([kind,f.idx]);
    const tokens=p.header.schema.slice(4).split('_').map(Number);
    assert(tokens.length===2||tokens.length===3);
    const candidates=[['modeller',tokens[0]],['schema',tokens[1]],['base',tokens.at(-1)]];
    for(const [role,v] of candidates){
     if(v===value)matches.push([kind,f.idx,role]);
     for(const d of [-4,-2,2,4])if(tail.readUInt32LE(165+d)===v)shifts.push([kind,f.idx,role,d]);
    }
    if(kind==='primary'&&f.idx===frames[0].idx)add('firstPrimaryComplete');
   }
  }
  out.push({group,h,stream:s,cfg,saveCode,currentSelection:q?.sel?.selected??null,
    sameSelectedScope:q?.sel?.selected===cfg,historyCreated:rest[4],historyLast:rest[2],
    counts,matches,shifts,descriptionMatches,historySameEntry:rest[1]>0,releaseEqualsSaveCode:tail.readUInt32LE(87)===saveCode,zeroCandidate:value===0});
 }
}
assert.equal(scope.size,0);
out.sort((a,b)=>a.group.localeCompare(b.group)||a.h.localeCompare(b.h)||a.stream-b.stream);
console.log(JSON.stringify(out));
