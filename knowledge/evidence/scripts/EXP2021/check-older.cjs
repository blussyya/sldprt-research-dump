'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const {createHash}=require('node:crypto'),{createInterface}=require('node:readline');
const [R,mode]=process.argv.slice(2);
const H=require(path.resolve(R)+'/src/container/history');
const literal=Buffer.concat([Buffer.from('ffff01001600','hex'),Buffer.from('moPrtExplViewManager_c')]);
const empty=Buffer.from('fffeff00','hex'),D=b=>createHash('sha256').update(b).digest('hex');
const C={},proof=[],files=new Set();
const add=(k,n=1)=>C[k]=(C[k]??0)+n;
const date=r=>r.date?1000*r.date.year+r.date.day:0;
const lengths=new Map([[199,83],[203,83],[223,87]]);
(async()=>{
for await(const l of createInterface({input:process.stdin})){
 const [h,code,ss]=JSON.parse(l);
 const k=ss.find(x=>x[1].endsWith('History'));let hs=[];
 if(k)try{hs=H.parseHistory(Buffer.from(k[2],'base64'));}catch{}
 for(const [i,n,w] of ss){
  if(!/(?:^|\/)Config-\d+$/.test(n))continue;
  add('scannedConfigStreams');
  const b=Buffer.from(w,'base64'),a=b.lastIndexOf(literal);
  if(a<0)continue;
  const x=b.subarray(a),o=lengths.get(x.length);
  if(!o)continue;
  add('observedWidths');
  if(!x.subarray(o+18,o+22).equals(empty) || (o===87&&!x.subarray(46,50).equals(empty)) ||
     (o===83&&x.subarray(46,50).equals(empty))){
   add('CStringGuardRefusal');continue;
  }
  files.add(h);
  const U=j=>x.readUInt32LE(j),v=U(o),bld=U(o+12);
  const same=(j,k)=>hs.some(r=>r.version===U(j)&&date(r)===U(k));
  const rows=hs.map((r,i0)=>[r,i0]).filter(([r])=>r.version===v&&date(r)===bld);
  const hasEarlier=rows.some(([,i0])=>i0<hs.length-1),hasLast=rows.some(([,i0])=>i0===hs.length-1);
  const ctr=[-4,-2,2,4].map(d=>[same(o+d,o+12),same(o,o+12+d),same(o+d,o+12+d)]);
  const alternateOffset=o===83?87:83;
  const alternate=same(alternateOffset,alternateOffset+12);
  add('acceptedFrames');
  add('jointHistoryPairs',+!!rows.length);
  add('earlierOnly',+(hasEarlier&&!hasLast));
  add('lastEntry',+hasLast);
  add('shiftedPairs',ctr.flat().filter(Boolean).length);
  add('alternateCanonicalPairs',+alternate);
  proof.push([h,i,code,a,b.length,x.length,o,rows.length,hasEarlier,hasLast,ctr,alternate,D(x)]);
 }
}
console.log(JSON.stringify({counts:C,files:files.size,rows:proof.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1])}));
})().catch(e=>{console.error(e);process.exitCode=1;});
