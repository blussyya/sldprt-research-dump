'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,ROOT,WJSON,MODE]=process.argv.slice(2);
const Z=require(R+'/src/container/modern');
const want=new Set(JSON.parse(WJSON)),seen=new Set(),C={},totals={},rows=[],refused=[];
const names=['Preview','PreviewPNG','Contents/DisplayLists','Contents/Definition','swXmlContents/Features','swXmlContents/KeyWords','Contents/Config-0-ResolvedFeatures','Contents/Config-0-Partition'];
const allowedNames=names.map(s=>Buffer.from([...Buffer.from(s)].map(x=>((x<<4)|(x>>>4))&255)));
function inc(m,k,n=1){m[k]=(m[k]||0)+n;}
function checkModern(b,es){
 const u16=a=>b.readUInt16LE(a),u32=a=>b.readUInt32LE(a);
 assert(b.subarray(4,8).equals(Buffer.from([0,0,0,4])),'headerWord');
 let valid=[];
 for(let at=b.length-22;at>=Math.max(8,b.length-65536);at--){
  if(u32(at+4)!==0||u16(at+8)!==es.length||u16(at+10)!==es.length||u16(at+20)!==0||8+u32(at+12)+u32(at+16)!==at)continue;
  let q=8+u32(at+16),dir=q,cs=null,ls=null,ok=true,rec=[];
  for(const e of es){
   if(q+46>at){ok=false;break;}
   let n=u16(q+28),end=q+46+n+u16(q+30)+u16(q+32),a=e.header;
   if(end>at||a+30+n>b.length||8+u32(q+42)!==a||u16(a+26)!==n||u32(q+16)!==e.crc||u32(q+20)!==e.compSize||u32(q+24)!==e.size||!b.subarray(q+46,q+46+n).equals(b.subarray(a+30,a+30+n))||cs!==null&&u32(q)!==cs||ls!==null&&u32(a)!==ls){ok=false;break;}
   cs=u32(q);ls=u32(a);rec.push([a,q,end]);q=end;
  }
  if(ok)valid.push([at,dir,q,rec]);
 }
 assert.equal(valid.length,1,'directoryCount');
 const [eo,dir,before,rec]=valid[0],post=eo+22,book=[];
 let prior=8,gaps=[];
 for(let i=0;i<es.length;i++){
  const e=es[i],a=e.header,z=e.dataStart+e.compSize;
  assert(prior<=a&&a<e.dataStart&&e.dataStart<=z&&z<=dir,'localBounds');
  assert.equal(e.dataStart,a+30+u16(a+26)+u16(a+28),'localNameExtent');
  if(prior<a)gaps.push([prior,a,u32(a+10)]);
  book.push([a,e.dataStart,'local']);
  if(e.compSize)book.push([e.dataStart,z,'deflate']);
  prior=z;
  book.push([rec[i][1],rec[i][2],'central']);
 }
 assert.equal(prior,dir,'lastLocalToDirectory');
 book.push([0,8,'fileHeader'],[eo,post,'end']);
 function finish(widths,blocks,form){
  book.sort((a,b)=>a[0]-b[0]);let pos=0,merged=[],counts={};
  for(const[a,z,k]of book){
   assert(pos===a&&a<z&&z<=b.length,'completePhysicalPartition');pos=z;inc(counts,k,z-a);
   if(merged.length&&merged.at(-1)[1]===a&&merged.at(-1)[2]===k)merged.at(-1)[1]=z;
   else merged.push([a,z,k]);
  }
  assert.equal(pos,b.length,'completePhysicalEnd');
  return {counts,merged,spans:book.length,eo,recHash:createHash('sha256').update(JSON.stringify(rec.map(([a,q])=>[a,q,a+10,q+12]))).digest('hex'),widths,blocks,form};
 }
 if(!gaps.length){
  assert(es[0].header===8&&before===eo&&post===b.length,'completeFillerFreeForm');
  return finish([0,0,0],[0,0,0,0],'fillerFree');
 }
 assert(gaps[0][0]===8,'firstGap');
 function namedBlock(a,w,stamp,central=false,ptr=0){
  const fits=[];
  for(let n=5;n<=14;n++){
   const q=a+n,head=q+(central?2:0),nameAt=q+(central?42:26);
   if(nameAt>a+w)continue;
   if(central&&u16(q)!==0)continue;
   if(u16(head)!==20||u16(head+2)!==6||u16(head+4)!==8||u32(head+6)!==stamp)continue;
   const size=n*w;
   if(u32(head+10)!==2*size||u32(head+14)!==Math.floor(size/2)||u32(head+18)!==size||u16(head+24)!==0)continue;
   const len=u16(head+22),z=nameAt+len;
   if(z>a+w||!allowedNames.some(v=>v.length===len&&v.equals(b.subarray(nameAt,z))))continue;
   if(central&&(!b.subarray(q+28,q+38).every(x=>x===0)||u32(q+38)!==ptr-8))continue;
   fits.push([a,q,z,a+w]);
  }
  return fits.length===1?fits[0]:null;
 }
 function endBlock(a,w,cw){
  const fits=[];
  for(let n=5;n<=14;n++){
   const q=a+n,z=q+18;if(z>a+w)continue;
   if(u32(q)!==0||u16(q+4)!==es.length||u16(q+6)!==es.length||u32(q+8)!==cw||u32(q+12)!==n*w*5||u16(q+16)!==0)continue;
   fits.push([a,q,z,a+w]);
  }
  return fits.length===1?fits[0]:null;
 }
 function addBlocks(blocks,kind){
  for(const[a,q,z,end]of blocks){
   assert(a<q&&q<z&&z<=end,'fillerExtent');
   book.push([a,q,'literal'],[q,z,'filler.'+kind]);
   if(z<end)book.push([z,end,'literal']);
  }
 }
 let lChoices=[];
 for(let w=85;w<=100;w++){
  if((gaps[0][1]-8)%w!==0||gaps.slice(1).some(([a,z])=>z-a!==w))continue;
  let block=[],ok=true;
  for(const[a,z,stamp]of gaps)for(let x=a;x<z;x+=w){
   const f=namedBlock(x,w,stamp);if(!f){ok=false;break;}block.push(f);
  }
  if(ok)lChoices.push([w,block]);
 }
 if(lChoices.length!==1)return {reason:'localFiller',count:lChoices.length,unknownBytes:gaps.reduce((s,[a,z])=>s+z-a,0)+eo-before+b.length-post};
 const [lw,lblocks]=lChoices[0];addBlocks(lblocks,'local');
 let tailChoices=[];
 for(let ew=42;ew<=57;ew++){
  const after=(b.length-post)/ew;if(!Number.isInteger(after))continue;
  for(let pre=1;pre<=4;pre++)for(let count=3;count<=9;count++){
   const cw=(eo-before-pre*ew)/count;if(!Number.isInteger(cw)||cw<101||cw>116)continue;
   let cb=[],eb=[],ok=true,ptr=es.at(-1).header,stamp=u32(ptr+10);
   for(let j=0;j<count;j++){let f=namedBlock(before+j*cw,cw,stamp,true,ptr);if(!f){ok=false;break;}cb.push(f);}
   if(!ok)continue;
   const start=before+count*cw;
   for(let j=0;j<pre+after;j++){
    const a=j<pre?start+j*ew:post+(j-pre)*ew;
    let f=endBlock(a,ew,cw);if(!f){ok=false;break;}eb.push(f);
   }
   if(ok)tailChoices.push([cw,ew,pre,after,cb,eb]);
  }
 }
 if(tailChoices.length!==1)return {reason:'tailFiller',count:tailChoices.length,unknownBytes:eo-before+b.length-post};
 const [cw,ew,pre,after,cb,eb]=tailChoices[0];
 addBlocks(cb,'central');addBlocks(eb,'end');
 return finish([lw,cw,ew],[lblocks.length,cb.length,pre,after],'filler');
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const b=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(b).digest('hex');
 if((MODE==='original'?!want.has(h):want.has(h))||seen.has(h))continue;seen.add(h);
 if(Z.isOLE2(b)){inc(C,'oleSkipped');continue;}inc(C,'modern');
 try{
  const es=Z.readDirectory(b);assert(es,'readerDirectory');
  const P=checkModern(b,es);
  if(P.reason){inc(C,P.reason);refused.push([h,P.reason,P.count,P.unknownBytes]);continue;}
  inc(C,'completeCoverage');inc(C,P.form);inc(C,'entries',es.length);inc(C,'spans',P.spans);inc(C,'physicalBytes',b.length);
  inc(C,'localBlocks',P.blocks[0]);inc(C,'centralBlocks',P.blocks[1]);inc(C,'beforeEndBlocks',P.blocks[2]);inc(C,'afterEndBlocks',P.blocks[3]);
  for(const[k,n]of Object.entries(P.counts))inc(totals,k,n);
  rows.push([h,b.length,P.eo,es.length,P.spans,P.widths,P.blocks,P.counts,P.recHash,createHash('sha256').update(JSON.stringify(P.merged)).digest('hex'),P.form]);
 }catch(e){inc(C,'guardRefused');refused.push([h,'guard',e.code==='ERR_ASSERTION'?e.message.split('\n')[0]:'readBounds']);}
}
assert.equal(seen.size,MODE==='original'?217:1000);
assert.equal(C.modern,MODE==='original'?178:661);
console.log(JSON.stringify({counts:C,totals,rows:rows.sort((a,b)=>a[0].localeCompare(b[0])),refused:refused.sort()}));
