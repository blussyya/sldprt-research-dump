'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,ROOT,WJSON,MODE]=process.argv.slice(2);
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const want=new Set(JSON.parse(WJSON)),seen=new Set(),C={},totals={},rows=[],refused=[];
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
 return {entries,chain,version,ss,fat,ids,difat:[...seenDif],miniFatStart:u32(60),miniFatCount:u32(64)};
}

function allocation(b,d){
 const {ss,fat,ids,difat,chain,miniFatStart,miniFatCount,entries}=d;
 assert.equal(b.length%ss,0);const n=b.length/ss-1;
 assert(fat.length>=n);
 const usedMini=new Set(),book=[],at=i=>{assert(Number.isInteger(i)&&i>=0&&i<n);return(i+1)*ss;};
 function span(a,z,k){
  assert(Number.isSafeInteger(a)&&Number.isSafeInteger(z)&&a>=0&&a<z&&z<=b.length);
  book.push([a,z,k]);
 }
 function sector(i,k){const a=at(i);span(a,a+ss,k);}
 function walk(start,table,limit){
  let id=start,seen=new Set(),out=[];
  while(id!==END){
   assert(Number.isInteger(id)&&id>=0&&id<limit&&id<table.length&&!seen.has(id));
   seen.add(id);out.push(id);id=table[id];
  }
  return out;
 }
 function sized(start,table,limit,size,unit){
  if(size===0)return[];
  const nodes=walk(start,table,limit);assert.equal(nodes.length,Math.ceil(size/unit));return nodes;
 }
 span(0,ss,'oleHeader');
 for(const i of difat)sector(i,'difat');
 for(const i of ids)sector(i,'fat');
 for(const i of chain)sector(i,'directory');
 const mfs=miniFatCount?walk(miniFatStart,fat,n):[];
 assert.equal(mfs.length,miniFatCount);
 const mf=[];
 for(const i of mfs){
  sector(i,'miniFat');const a=at(i);
  for(let k=0;k<ss;k+=4)mf.push(b.readUInt32LE(a+k));
 }
 const root=entries.find(x=>x.type===5),mini=sized(root.start,fat,n,root.size,ss);
 assert(root.size%64===0);
 for(const e of entries.filter(x=>x.type===2)){
  const small=e.size<4096,step=small?64:ss;
  const nodes=sized(e.start,small?mf:fat,small?Math.floor(root.size/64):n,e.size,step);
  let pos=0;
  for(const i of nodes){
   if(small){assert(!usedMini.has(i));usedMini.add(i);}
   const a=small?at(mini[Math.floor(i*64/ss)])+(i*64)%ss:at(i);
   const size=Math.min(step,e.size-pos);
   span(a,a+size,small?'miniStream':'stream');
   if(size<step)span(a+size,a+step,'sectorTail');
   pos+=size;
  }
  assert.equal(pos,e.size);
 }
 for(let i=0;i<n;i++)if(fat[i]===FREE)sector(i,'freeSector');
 for(let j=0;j<mini.length;j++)for(let k=0;k<ss;k+=64){
  const id=(j*ss+k)/64;
  if(usedMini.has(id))continue;
  const a=at(mini[j])+k;
  if(id*64>=root.size)span(a,a+64,'miniRootTail');
  else if(mf[id]===FREE)span(a,a+64,'freeMini');
 }
 book.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2].localeCompare(b[2]));
 let pos=0,counts={},merged=[],gaps=[],overlap=0;
 for(const[a,z,k]of book){
  if(a<pos){overlap++;continue;}
  if(a>pos)gaps.push([pos,a]);
  pos=z;inc(counts,k,z-a);
  if(merged.length&&merged.at(-1)[1]===a&&merged.at(-1)[2]===k)merged.at(-1)[1]=z;
  else merged.push([a,z,k]);
 }
 if(pos<b.length)gaps.push([pos,b.length]);
 return {counts,merged,gaps,overlap,spans:book.length,streamEntries:entries.filter(x=>x.type===2).length};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const b=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(b).digest('hex');
 if((MODE==='original'?!want.has(h):want.has(h))||seen.has(h))continue;seen.add(h);
 if(!Z.isOLE2(b)){inc(C,'modernSkipped');continue;}inc(C,'ole');
 try{
  const d=rawDirectory(b),check=O.read(b);
  assert.deepEqual(d.entries.map(x=>[x.name,x.type,x.start,x.size]),check.entries.map(x=>[x.name,x.type,x.start,x.size]));
  const A=allocation(b,d);inc(C,'exactDirectoryAgreement');inc(C,'streamEntries',A.streamEntries);
  inc(C,'spans',A.spans);inc(C,'physicalBytes',b.length);
  inc(C,'gaps',A.gaps.length);inc(C,'gapBytes',A.gaps.reduce((s,[a,z])=>s+z-a,0));inc(C,'overlaps',A.overlap);
  if(!A.gaps.length&&!A.overlap)inc(C,'completeCoverage');
  for(const[k,n]of Object.entries(A.counts))inc(totals,k,n);
  // Names and payload bytes are not emitted. Extents describe generic container allocation only.
  rows.push([h,b.length,d.ss,A.streamEntries,A.spans,A.counts,A.gaps,A.overlap,createHash('sha256').update(JSON.stringify(A.merged)).digest('hex')]);
 }catch(e){inc(C,'allocationRefused');refused.push([h,'allocationGuard']);}
}
assert.equal(seen.size,MODE==='original'?217:1000);
assert.equal(C.ole,MODE==='original'?39:339);
console.log(JSON.stringify({counts:C,totals,rows:rows.sort((a,b)=>a[0].localeCompare(b[0])),refused:refused.sort()}));
