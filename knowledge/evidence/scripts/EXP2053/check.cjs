'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ORI,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),X=require(R+'/src/parasolid/xt');
const P=require(R+'/src/parasolid/partition'),D=require(R+'/src/container/blast');
const sha=b=>createHash('sha256').update(b).digest('hex');
const p1894=JSON.parse(fs.readFileSync(S+'/EXP1894/final.json'));
const p1458=JSON.parse(fs.readFileSync(S+'/EXP1458/proof.json'));
const wanted=new Map();
for(const a of p1458.filter(q=>['3a1007ea','06b5063b','30cc9242'].includes(q.h.slice(0,8))))
 wanted.set(a.h,{a,group:a.h.startsWith('30cc9242')?'net':'original',control:false,legacy:false});
for(const q of p1894.filter(q=>['77b81e1c','ab35db15','fd0dac44'].includes(q.h.slice(0,8)))) {
 const [f]=q.frames;
 wanted.set(q.h,{a:q,group:q.group,control:true,legacy:f.encoding!=='partition',source:f.source,expected:f});
}
assert.equal(wanted.size,6);
const allow=/^(?:Contents\/)?(?:Header2?|History|Definition|CMgr(?:Hdr2?)?|ModelStamps|Default|(?:Config-\d+)(?:-(?:Body|Partition|ModelHeader))?)$/i;
const out=[],lim=2<<20;
const ps=Buffer.from([80,83,0,0]),text=Buffer.from(': TRANSMIT FILE');
function probeSignature(b){
 if(b.length<16)return false;
 if(b.subarray(0,4).equals(ps)){
  const n=b.readInt16BE(4),p=6+n;
  if(n<0||p+8>b.length)return false;
  const l=b.readInt32BE(p);
  return l>=8&&l<=64&&p+4+l<=b.length&&/^SCH_\d+(?:_\d+)?_(?:13006|9008)$/.test(b.toString('ascii',p+4,p+4+l));
 }
 if(b[0]!==66)return false;
 const n=b.readInt32LE(1),p=5+n;
 if(n<text.length||p+8>b.length||!b.subarray(5,5+text.length).equals(text))return false;
 const l=b.readInt32LE(p);
 return l>=8&&l<=64&&p+4+l<=b.length&&/^SCH_\d+(?:_\d+)?_(?:13006|9008)$/.test(b.toString('ascii',p+4,p+4+l));
}
function native(b) {
 if(!probeSignature(b))return {status:'notRecognizedNativePrefix'};
 const g=X.parse(b,true,{maxNodes:200000});
 if(g.error||!g.terminated||g.consumed!==b.length||g.total!==b.length)return {status:'nativeGrammarRejected'};
 return {status:'completeNativeTransmit',digest:sha(b),bytes:b.length,counts:[12,14,16,18,101].map(t=>g.nodes.filter(n=>n.type===t).length)};
}
const dcl=(b,i)=>i+2<=b.length&&[0,1].includes(b[i])&&b[i+1]>=4&&b[i+1]<=6;
const zlib=(b,i)=>i+2<=b.length&&(b[i]&15)===8&&b[i]>>4<=7&&((b[i]<<8)|b[i+1])%31===0&&!(b[i+1]&32);
function payload(b,i,z0,mode,outlen=null){
  let decoded=b.subarray(i,z0);
  try{
   if(mode==='dcl'){
    const a=D.blast(decoded,{maxOutput:lim});if(a.consumed!==decoded.length)return {status:'compressedInputNotFullyConsumed'};
    decoded=Buffer.from(a.data);
   }
   if(mode==='zlib'){
    const a=z.inflateSync(decoded,{info:true,maxOutputLength:lim});if(a.engine.bytesWritten!==decoded.length)return {status:'compressedInputNotFullyConsumed'};
    decoded=a.buffer;
   }
  }catch{return {status:'boundedInflationRejected'};}
  if(outlen!==null&&decoded.length!==outlen)return {status:'declaredExpandedSizeMismatch'};
  return native(decoded);
}
function scan(b){
 const prefix=[],bounded=[],chunk=[];
 for(let i=0;i<b.length;i++){
  const neutral=b.subarray(i,i+4).equals(ps),bare=b[i]===66&&b.subarray(i+5,i+5+text.length).equals(text);
  if(neutral||bare){
    if(!probeSignature(b.subarray(i)))prefix.push([i,neutral?'PS':'B','schemaPrefixRejected']);
    else{
      const q=native(b.subarray(i));
      prefix.push([i,neutral?'PS':'B',q.status,q.digest??null]);
    }
  }
  if(i+8>b.length)continue;
  const n=b.readUInt32LE(i),a=i+4,e=a+n;
  if(n>=8&&e<=b.length)for(const m of ['dcl','zlib','raw']){
    if(!(m==='dcl'?dcl(b,a):m==='zlib'?zlib(b,a):probeSignature(b.subarray(a,e))))continue;
    bounded.push([i,a,e,m,payload(b,a,e,m)]);
  }
  if(n<16||n>lim||i+16>b.length)continue;
  const m=b.readUInt32LE(i+4),j=i+8,k=j+m;
  if(m<8||k>b.length)continue;
  for(const mode of ['dcl','zlib']){
    if(!(mode==='dcl'?dcl(b,j):zlib(b,j)))continue;
    chunk.push([i,j,k,mode,payload(b,j,k,mode,n)]);
  }
 }
 return {prefix,bounded,chunk};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=sha(raw),q=wanted.get(h);
 if(!q||q.group!==group)continue;wanted.delete(h);
 const ole=Z.isOLE2(raw)?O.read(raw):null,all=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 const extra=e=>h.startsWith('3a1007ea')&&['ISolidWorksInformation','Biography'].includes(e.name);
 const selected=q.control?all.filter(e=>e.name===q.source):all.filter(e=>allow.test(e.name)||extra(e));
 assert(selected.length>0&&(!q.control||selected.length===1));
 const streams=[];
 for(const e of selected){
   assert(allow.test(e.name)||extra(e));let b;
   if(ole)b=Buffer.from(ole.stream(e));
   else{
    const r=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size),info:true});
    assert(r.engine.bytesWritten===e.compSize&&r.buffer.length===e.size&&Z.crc32(r.buffer)===e.crc);b=r.buffer;
   }
   if(q.control)assert.equal(sha(b),q.expected.streamDigest);
   else if(!extra(e)){
     const k=q.a.streams.filter(k=>k.name===e.name);
     assert(k.length===1&&k[0].sha===sha(b)&&k[0].bytes===b.length);
   }
   const result=scan(b);
   let checkedPartition=null;
   if(e.name.endsWith('-Partition')){
      const s=P.sections(b,0);assert(!s.error&&s.out[0]?.kind==='partition');
      const c=Buffer.from(s.out[0].body),n=native(c);
      assert(n.status==='completeNativeTransmit');
      if(q.control)assert(q.expected.expandedDigest===n.digest&&n.counts[0]>0&&n.counts[1]>0);
      else assert(n.counts[0]===0&&n.counts[1]===0);
      checkedPartition={...n,sections:s.out.map(e=>[e.start,e.kind,e.body.length])};
   }
   if(q.control&&q.legacy){
      const l=result.bounded.filter(([x,a,e,m,r])=>x===0&&a===4&&e===b.length&&r.status==='completeNativeTransmit');
      assert(l.length===1&&l[0][4].digest===q.expected.expandedDigest);
   }
   const successes=[...result.bounded,...result.chunk].filter(v=>v[4].status==='completeNativeTransmit');
   if(!q.control){
     for(const x of successes){
       x[4].previousPartitionHead=x[4].digest===checkedPartition?.digest;
       assert(x[4].previousPartitionHead);
     }
     assert(result.prefix.every(y=>y[2]!=='completeNativeTransmit'));
   }
   const exactControls=[];
   for(const [a,start,stop,m,v] of successes){
      if(exactControls.some(q=>q.start===start&&q.stop===stop&&q.mode===m))continue;
      const shifts=[
        ['truncated',payload(b,start,stop-1,m)],
        ['shiftedStart',payload(b,start+1,stop,m)],
        ['extraByte',payload(Buffer.concat([b.subarray(start,stop),Buffer.from([0])]),0,stop-start+1,m)]
      ];
      assert(shifts.every(x=>x[1].status!=='completeNativeTransmit'));
      exactControls.push({start,stop,mode:m,refusals:shifts.map(([x,v])=>[x,v.status])});
   }
   streams.push({kind:e.name.replace(/^Contents\//,''),directory:all.indexOf(e),bytes:b.length,digest:sha(b),partition:checkedPartition,exactControls,...result});
 }
 out.push({h,code:q.a.code,group,control:q.control,streamCount:all.length,streams,unopened:all.length-streams.length});
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
