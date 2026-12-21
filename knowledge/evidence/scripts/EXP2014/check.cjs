'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const {createHash}=require('node:crypto'),{createInterface}=require('node:readline');
const [R,mode,scope]=process.argv.slice(2);
const H=require(path.resolve(R)+'/src/container/history');
const marker=Buffer.concat([Buffer.from('ffff01001600','hex'),Buffer.from('moPrtExplViewManager_c')]);
assert.equal(marker.length,28);
const digest=b=>createHash('sha256').update(b).digest('hex');
const W=new Map(),C={},stats=[],scopeKeys=new Set(),files=new Set();
if(mode==='original')for(const [h,i,c,a,z]of JSON.parse(fs.readFileSync(scope)).rows){
 const k=h+':'+i; W.set(k,[...(W.get(k)??[]),[a,z,c]]);
}
else assert.equal(mode,'net');
const add=(k,n=1)=>{C[k]=(C[k]??0)+n;};
const build=r=>r.date===null?0:r.date.year*1000+r.date.day;
(async()=>{
for await(const line of createInterface({input:process.stdin})){
 const [h,c,ss]=JSON.parse(line);const H0=ss.find(x=>x[1].endsWith('History'));
 let hs=[];if(H0)try {hs=H.parseHistory(Buffer.from(H0[2],'base64'));}catch{}
 if(!hs.length)add('filesWithoutHistory');
 for(const [i,n,w]of ss){
   if(!/(?:^|\/)Config-\d+$/.test(n))continue;
   add('scannedConfigStreams');
   const b=Buffer.from(w,'base64'),k=h+':'+i;
   const wants=mode==='original'?(W.get(k)??[]):[[b.length-231,b.length,c]];
   if(mode==='original')W.delete(k);
   for(const [a,z,code]of wants){
     assert.equal(c,code);
     if(a<0||!b.subarray(a,a+28).equals(marker)){
       assert(mode==='net');continue;
     }
     const x=b.subarray(a,z);
     assert.equal(x.length,231);
     assert.equal(z,b.length);
     add('literalFramed');
     const U=(j)=>x.readUInt32LE(j),sig=U(87),v=U(99),rev=U(165);
     const both=hs.map((r,j)=>[r,j]).filter(([r,j])=>r.version===sig&&build(r)===v);
     const latest=both.some(([,j])=>j===hs.length-1),older=both.some(([,j])=>j<hs.length-1),created=both.some(([r])=>r.created);
     const hasRelease=hs.some(r=>r.version===sig),hasBuild=hs.some(r=>build(r)===v);
     const swapped=hs.some(r=>r.version===v&&build(r)===sig);
     const offsets=[-4,-2,2,4],wrongCodes=offsets.map(d=>hs.some(r=>r.version===U(87+d)&&build(r)===v));
     const wrongBuilds=offsets.map(d=>hs.some(r=>r.version===sig&&build(r)===U(99+d)));
     const nontrivial=x[195]===x[38]+1&&x[38]!==0;
     if(both.length){
       add('sameEntry');if(latest)add('includesLast');if(older)add('includesEarlier');
       if(older&&!latest)add('earlierOnly');if(created)add('includesCreated');
       if(both.length>1)add('multipleHistoryRows');
     } else {
       add('noJointHistory');if(hasRelease)add('releaseOnly');if(hasBuild)add('buildOnly');
     }
     add('rawAdjacentCounterRelationship',+nontrivial);
     add('displacedReleaseHits',wrongCodes.filter(Boolean).length);
     add('displacedBuildHits',wrongBuilds.filter(Boolean).length);
     add('swappedHistoryHits',+swapped);
     const classCopy=b.lastIndexOf(marker,a-1);if(classCopy>=0)add('earlierSameLiteral');
     const revisionCopies=[];
     for(let p0=0;p0+4<=a;p0++)if(rev&&b.readUInt32LE(p0)===rev)revisionCopies.push(p0);
     add('earlierRepeatOfUnassignedRevision',+!!revisionCopies.length);
     files.add(h);scopeKeys.add(k);
     stats.push([h,i,c,a,z,sig===c,both.length,latest,older,created,hasRelease,hasBuild,wrongCodes,wrongBuilds,
          swapped,nontrivial,revisionCopies.length,digest(x),digest(x.subarray(87,103))]);
   }
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify({counts:C,files:files.size,streams:scopeKeys.size,rows:stats.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1])}));
})().catch(e=>{console.error(e);process.exitCode=1;});
