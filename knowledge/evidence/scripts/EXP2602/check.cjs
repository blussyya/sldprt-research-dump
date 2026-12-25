'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,ORIGINAL,NET,WJSON]=process.argv.slice(2);
const Z=require(R+'/src/container/modern');
const want=new Set(JSON.parse(WJSON));
const cohort={},records=[],seenAll=new Set();
const expectedC0='0,20,6,8,0,0,0,0,0',expectedC1='0,20,6,8,0,0,0,1,0';
function inc(m,k,n=1){m[k]=(m[k]||0)+n;}
for(const [MODE,ROOT]of [['original',ORIGINAL],['net',NET]]){
 const seen=new Set(),C={},fixedC={},fixedL={},rows=[];
 cohort[MODE]={counts:C,fixedC,fixedL,rows};
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const b=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(b).digest('hex');
 if((MODE==='original'?!want.has(h):want.has(h))||seen.has(h))continue;seen.add(h);
 if(Z.isOLE2(b)){inc(C,'ole');continue;}
 inc(C,'modern');
 const es=Z.readDirectory(b);if(!es){inc(C,'directoryRefused');continue;}
 const u16=a=>b.readUInt16LE(a),u32=a=>b.readUInt32LE(a);
 let valid=[];
 for(let at=b.length-22;at>=Math.max(8,b.length-65536);at--){
  if(u32(at+4)!==0||u16(at+8)!==es.length||u16(at+10)!==es.length||u16(at+20)!==0||8+u32(at+12)+u32(at+16)!==at)continue;
  let q=8+u32(at+16),cs=null,ls=null,ok=true,physical=[];
  for(const e of es){
   if(q+46>at){ok=false;break;}
   let n=u16(q+28),end=q+46+n+u16(q+30)+u16(q+32),a=e.header;
   if(end>at||a+30+n>b.length||8+u32(q+42)!==a||u16(a+26)!==n||u32(q+16)!==e.crc||u32(q+20)!==e.compSize||u32(q+24)!==e.size||!b.subarray(q+46,q+46+n).equals(b.subarray(a+30,a+30+n))||cs!==null&&u32(q)!==cs){ok=false;break;}
   if(ls!==null&&u32(a)!==ls){ok=false;break;}cs=u32(q);ls=u32(a);physical.push([a,q]);q=end;
  }
  if(ok)valid.push([at,physical]);
 }
 if(valid.length!==1){inc(C,'independentDirectoryRefused');continue;}
 const [end,recs]=valid[0];inc(C,'independentDirectory');
 let lsig=u32(recs[0][0]),csig=u32(recs[0][1]),esig=u32(end);
 assert.equal(recs.length,es.length);inc(C,'entries',recs.length);
 if(new Set([lsig,csig,esig]).size===3)inc(C,'threeDistinctSignatures');
 if(b.subarray(4,8).equals(Buffer.from([0,0,0,4])))inc(C,'trailingHeaderWord');
 let ordered=true,prev=-1,stampCopies=0;
 for(const [a,q]of recs){
  if(a<=prev)ordered=false;prev=a;
  const lc=[u16(a+4),u16(a+6),u16(a+8),u16(a+28)].join(',');
  const cc=[u16(q+4),u16(q+6),u16(q+8),u16(q+10),u16(q+30),u16(q+32),u16(q+34),u16(q+36),u32(q+38)].join(',');
  inc(fixedL,lc);inc(fixedC,cc);
  if(cc===expectedC0||cc===expectedC1)inc(C,'knownCentralFixedTuple');
  if(lc==='20,6,8,0')inc(C,'knownLocalFixedTuple');
  if(u32(a+10)===u32(q+12))stampCopies++;
 }
 if(ordered)inc(C,'orderedLocalOffsets');
 inc(C,'stampCopies',stampCopies);
 const key=u32(0),sig=[lsig,csig,esig].join(':');
 // Use raw words only for in-memory equality, never emit them.
 records.push({mode:MODE,h,key,sig,parts:[lsig,csig,esig]});
 assert(!seenAll.has(h));seenAll.add(h);
 rows.push([h,b.length,end,recs.length,createHash('sha256').update(JSON.stringify(recs.map(([a,q])=>[a,q,a+10,q+12]))).digest('hex')]);
 }
 assert.equal(seen.size,MODE==='original'?217:1000);
 assert.equal(C.modern,MODE==='original'?178:661);
 assert.equal(C.independentDirectory,C.modern);
 rows.sort((a,b)=>a[0].localeCompare(b[0]));
}
const byKey=new Map(),byTriplet=new Map(),partMaps=[new Map(),new Map(),new Map()];
function add(m,k,row){if(!m.has(k))m.set(k,[]);m.get(k).push(row);}
for(const x of records){add(byKey,x.key,x);add(byTriplet,x.sig,x);x.parts.forEach((v,j)=>add(partMaps[j],v,x));}
const pairs={original:0,net:0,cross:0,originalSame:0,netSame:0,crossSame:0};
let conflict=[],differentKeysSameTriplet=0;
for(const rows of byKey.values()){
 for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++){
  const a=rows[i],b=rows[j],mode=a.mode===b.mode?a.mode:'cross';
  pairs[mode]++;if(a.sig===b.sig)pairs[mode+'Same']++;else conflict.push([a.h,b.h]);
 }
}
for(const rows of byTriplet.values())for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++)if(rows[i].key!==rows[j].key)differentKeysSameTriplet++;
let distinctKeys={},distinctTriplets={},sameKeyMultiCohort=0;
for(const MODE of ['original','net']){
 distinctKeys[MODE]=new Set(records.filter(x=>x.mode===MODE).map(x=>x.key)).size;
 distinctTriplets[MODE]=new Set(records.filter(x=>x.mode===MODE).map(x=>x.sig)).size;
}
for(const rows of byKey.values())if(new Set(rows.map(x=>x.mode)).size===2)sameKeyMultiCohort++;
const componentCrossKeyPairs=partMaps.map(m=>{let n=0;for(const rows of m.values())for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++)if(rows[i].key!==rows[j].key)n++;return n;});
assert.equal(records.length,839);const differentKeyPairs=records.length*(records.length-1)/2-pairs.original-pairs.net-pairs.cross;
console.log(JSON.stringify({cohort,keys:{distinctKeys,distinctTriplets,combinedDistinctKeys:byKey.size,combinedDistinctTriplets:byTriplet.size,sameKeyMultiCohort,pairs,conflict:conflict.sort(),differentKeysSameTriplet,differentKeyPairs,componentCrossKeyPairs}}));
