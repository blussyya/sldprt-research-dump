'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,ROOT,WJSON,MODE]=process.argv.slice(2);
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');
const want=new Set(JSON.parse(WJSON)),seen=new Set(),C={},byType={},sibling={},siblingRefused=[],timeRefused=[],rows=[],refused=[];
const FREE=0xffffffff,END=0xfffffffe;
function inc(m,k,n=1){m[k]=(m[k]||0)+n;}
function rawDirectory(b){
 const u16=a=>b.readUInt16LE(a),u32=a=>b.readUInt32LE(a);
 assert(b.length>=512);assert.equal(u16(28),0xfffe);
 const version=u16(26),ss=2**u16(30),nsector=Math.floor(b.length/ss)-1;
 assert((version===3&&ss===512)||(version===4&&ss===4096));
 function sector(i){assert(Number.isInteger(i)&&i>=0&&i<nsector);return b.subarray((i+1)*ss,(i+2)*ss);}
 function words(x){let a=[];for(let p=0;p<x.length;p+=4)a.push(x.readUInt32LE(p));return a;}
 let ids=[];for(let a=76;a<512;a+=4)if(u32(a)!==FREE)ids.push(u32(a));
 let next=u32(68),seenDif=new Set();
 for(let j=0;j<u32(72);j++){
  assert(!seenDif.has(next));seenDif.add(next);
  let w=words(sector(next));ids.push(...w.slice(0,-1).filter(x=>x!==FREE));next=w[w.length-1];
 }
 if(u32(72))assert.equal(next,END);
 assert.equal(ids.length,u32(44));assert.equal(new Set(ids).size,ids.length);
 let fat=[];for(const i of ids)fat.push(...words(sector(i)));
 let chain=[],dseen=new Set();next=u32(48);
 while(next!==END){
  assert(!dseen.has(next)&&next<fat.length);dseen.add(next);chain.push(next);sector(next);next=fat[next];
 }
 assert(chain.length>0);
 const entries=[];
 for(let j=0;j<chain.length;j++){
  let d=sector(chain[j]);
  for(let p=0;p+128<=d.length;p+=128){
   const type=d[p+66];if(type===0)continue;
   const n=d.readUInt16LE(p+64);assert(n>=2&&n<=64&&!(n&1));assert([1,2,5].includes(type));
   const name=d.subarray(p,p+n-2).toString('utf16le');
   const lo=d.readUInt32LE(p+120),hi=version===4?d.readUInt32LE(p+124):0;
   entries.push({id:j*(ss/128)+p/128,type,name,size:hi*4294967296+lo,start:d.readUInt32LE(p+116),left:d.readUInt32LE(p+68),right:d.readUInt32LE(p+72),child:d.readUInt32LE(p+76),color:d[p+67],trailingZero:d.readUInt16LE(p+n-2)===0,clsidZero:d.subarray(p+80,p+96).every(x=>x===0),stateZero:d.readUInt32LE(p+96)===0,created:d.readBigUInt64LE(p+100),modified:d.readBigUInt64LE(p+108),offset:(chain[j]+1)*ss+p});
  }
 }
 return {entries,chain,version,ss};
}
function tree(entries){
 const roots=entries.filter(x=>x.type===5);assert.equal(roots.length,1);
 const root=roots[0],nodes=new Map(entries.map(x=>[x.id,x])),visited=new Set([root.id]),edges=[];
 if(root.left!==FREE||root.right!==FREE)return {reason:'rootSibling'};
 const pending=[[root.child,root.id,1,'child']];let maxDepth=0;
 while(pending.length){
  const [id,parent,depth,kind]=pending.pop();
  if(id===FREE)continue;
  const e=nodes.get(id);
  if(!e||e.type===5)return {reason:'invalidEntryReference'};
  if(visited.has(id))return {reason:'multipleOrCyclicReference'};
  visited.add(id);maxDepth=Math.max(maxDepth,depth);edges.push([parent,id,kind]);
  if(e.type===2&&e.child!==FREE)return {reason:'streamChild'};
  pending.push([e.left,id,depth,'left'],[e.right,id,depth,'right']);
  if(e.type===1)pending.push([e.child,id,depth+1,'child']);
 }
 if(visited.size!==entries.length)return {reason:'unreachableEntries',reached:visited.size};
 return {edges:edges.sort((a,b)=>a[1]-b[1]),maxDepth};
}
function siblingChecks(h,entries){
 const nodes=new Map(entries.map(x=>[x.id,x])),out={};
 const compare=(a,b)=>a.length!==b.length?a.length-b.length:a.toUpperCase()<b.toUpperCase()?-1:a.toUpperCase()>b.toUpperCase()?1:0;
 for(const s of entries.filter(x=>x.type===1||x.type===5)){
  if(s.child===FREE){inc(out,'emptyChildTree');continue;}
  inc(out,'nonemptyChildTree');
  let ascii=true,ordered=true,redAdjacency=true,heights=true;
  const root=nodes.get(s.child);if(root.color===1)inc(out,'blackRoot');
  function walk(id,lo,hi,parentColor){
   if(id===FREE)return 1;
   const e=nodes.get(id);assert(e);
   if(!/^[\x20-\x7e]+$/.test(e.name))ascii=false;
   if(lo!==null&&compare(e.name,lo)<=0||hi!==null&&compare(e.name,hi)>=0)ordered=false;
   if(parentColor===0&&e.color===0)redAdjacency=false;
   const l=walk(e.left,lo,e.name,e.color),r=walk(e.right,e.name,hi,e.color);
   if(l!==r)heights=false;
   return l+(e.color===1?1:0);
  }
  walk(s.child,null,null,1);
  if(ascii){inc(out,'asciiTree');if(ordered)inc(out,'orderedAsciiTree');}
  if(redAdjacency)inc(out,'noRedAdjacency');
  if(heights)inc(out,'equalBlackHeight');else siblingRefused.push([h,s.id,s.child,'unequalBlackHeight']);
  if(ascii&&!ordered)siblingRefused.push([h,s.id,s.child,'asciiOrder']);
  if(!redAdjacency)siblingRefused.push([h,s.id,s.child,'redAdjacency']);
 }
 return out;
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const b=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(b).digest('hex');
 if((MODE==='original'?!want.has(h):want.has(h))||seen.has(h))continue;seen.add(h);
 if(!Z.isOLE2(b)){inc(C,'modernSkipped');continue;}inc(C,'ole');
 let d,ole;try{d=rawDirectory(b);ole=O.read(b);}catch(e){inc(C,'directoryParseRefused');refused.push([h,'directoryParse']);continue;}
 assert.deepEqual(d.entries.map(x=>[x.name,x.type,x.start,x.size]),ole.entries.map(x=>[x.name,x.type,x.start,x.size]));
 inc(C,'exactDirectoryAgreement');inc(C,'entries',d.entries.length);
 let t=tree(d.entries);
 if(t.reason){inc(C,t.reason);refused.push([h,t.reason,d.entries.length,t.reached??null]);}
 else{inc(C,'completeReachability');inc(C,'treeEdges',t.edges.length);for(const[k,n]of Object.entries(siblingChecks(h,d.entries)))inc(sibling,k,n);}
 const v=H.saved(ole.entries.map(x=>x.name),n=>{assert(/(?:^|\/)History$/.test(n));return ole.stream(ole.entries.find(x=>x.type===2&&x.name===n));});
 let seconds=new Set(v.history.filter(x=>x.time).map(x=>BigInt(Date.parse(x.time)/1000)));
 if(seconds.size)inc(C,'historyTimeFiles');
 if(v.error)inc(C,'historyRefused');
 let meta={};const root=d.entries.find(e=>e.type===5);
 for(const e of d.entries){
  const M=byType[e.type]||={};inc(M,'entries');
  if(e.trailingZero)inc(M,'nameTerminator');
  if(e.clsidZero)inc(M,'clsidZero');
  if(e.stateZero)inc(M,'stateZero');
  if(e.color===0||e.color===1)inc(M,'binaryColor');
  if(e.type===1){if(e.created<=e.modified)inc(M,'orderedTimeWords');else {inc(M,'invertedTimeWords');timeRefused.push([h,e.id,e.offset]);}if(e.created===e.modified)inc(M,'equalTimeWords');if(e.modified<=root.modified)inc(M,'modifiedNoLaterThanRoot');}
  for(const [k,x]of [['created',e.created],['modified',e.modified]]){
   if(x===0n){inc(M,k+'Zero');continue;}
   inc(M,k+'Nonzero');inc(meta,k+'Nonzero');
   const swapped=((x&0xffffffffn)<<32n)|(x>>32n);
   if(swapped>=116444736000000000n){const ss=(swapped-116444736000000000n)/10000000n;if(ss>=315532800n&&ss<2082758400n)inc(M,k+'SwappedWordDateRange');}
   if(x<116444736000000000n)continue;
   const ticks=x-116444736000000000n,sec=ticks/10000000n;
   if(sec>=315532800n&&sec<2082758400n)inc(M,k+'InDateRange');
   if(seconds.has(sec)){inc(M,k+'FloorHistory');inc(meta,k+'FloorHistory');if(ticks%10000000n===0n)inc(M,k+'ExactHistory');}
  }
 }
 rows.push([h,b.length,d.version,d.ss,d.entries.length,d.chain.length,v.version??v.history.at(-1)?.version??null,t.reason??null,t.maxDepth??null,meta,createHash('sha256').update(JSON.stringify(d.entries.map(e=>[e.id,e.offset,e.type,e.left,e.right,e.child]))).digest('hex'),d.chain]);
}
assert.equal(seen.size,MODE==='original'?217:1000);
assert.equal(C.ole,MODE==='original'?39:339);
console.log(JSON.stringify({counts:C,byType,sibling,siblingRefused:siblingRefused.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]),timeRefused:timeRefused.sort(),rows:rows.sort((a,b)=>a[0].localeCompare(b[0])),refused:refused.sort()}));
