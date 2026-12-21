'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const {createHash}=require('node:crypto');
const [S,wanted,archive]=process.argv.slice(2).map(x=>path.resolve(x));
const d=b=>createHash('sha256').update(b).digest('hex');
const {Reader}=require(S+'/EXP079/archive');
const W=new Map();
for(const q of JSON.parse(fs.readFileSync(wanted)).rows){
 const k=q[0]+':'+q[1];const all=W.get(k)??[];all.push(q);W.set(k,all);
}
const literal=(name)=>Buffer.concat([Buffer.from([255,255,1,0,name.length,0]),Buffer.from(name)]);
const u=(b,p)=>b.readUInt16LE(p);
const proof=[];
const marks=['suObList'];
const sentinel=Buffer.from('7dc39425ad49b2547dc39425ad49b2540000','hex');
const footers=[Buffer.alloc(12),Buffer.alloc(16),
 Buffer.concat([Buffer.alloc(8),Buffer.from('0000803e','hex'),Buffer.alloc(12)]),
 Buffer.concat([Buffer.alloc(8),Buffer.from('0000983a','hex'),Buffer.alloc(12)])];
function context(b,begin,end,ct){
  const a=begin+2;
  if(a<38||!b.subarray(a-18,a).equals(sentinel))return null;
  const x=b.readUInt32LE(a-38),y=b.readUInt32LE(a-34);
  if(!((x===1&&y===0)||(x===0xffffffff&&y===0xffffffff))||
        b.readUInt32LE(a-30)!==ct||b.readUInt32LE(a-26)!==0x200)return null;
  for(const footer of footers){
      if(!b.subarray(end,end+footer.length).equals(footer))continue;
      const z=end+footer.length;
      if(!b.subarray(z,z+4).equals(Buffer.from('fffeff24','hex')))continue;
      const text=b.toString('utf16le',z+4,z+76);
      if(!/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(text))continue;
      return d(Buffer.from(text,'utf8'));
  }
  return null;
}

function countAt(b,p){
 if(p+2>b.length)return null;
 const n=u(b,p);
 if(n!==65535)return [n,p+2];
 if(p+6>b.length)return null;
 return [b.readUInt32LE(p+2),p+6];
}
function parseRefs(b,p,n){
 const start=p;
 if(n<1||n>128)return null;
 const vals=[];
 for(let i=0;i<n;i++){
   if(p+2>b.length)return null;
   let x=u(b,p);p+=2;
   if(x===32767){
     if(p+4>b.length)return null;
     x=b.readUInt32LE(p);p+=4;
     if(x<32767||x>=0x80000000)return null;
   }else if(x>=32767)return null;
   vals.push(x);
 }
 const r=new Reader(b,1,{});
 r.p=start;
 const startNext=r.next;
 const y=vals.map(x=>r.object('read exact independently counted literal reference slot'));
 if(r.next!==startNext||r.classes.size||r.objects.size||r.p!==p||
    y.some((o,k)=>vals[k]===0?o!==null:o?.ref!==vals[k]))return null;
 return [vals,p];
}
function occurrences(b,end,needle,typed){
 const complete=[];
 for(let p=b.indexOf(needle);p>=0&&p+needle.length<=end;p=b.indexOf(needle,p+1)){
   const row=typed.get(p+':'+(p+needle.length))??null;
   complete.push([p,row]);
 }
 return complete;
}
for(const line of fs.readFileSync(archive,'utf8').trim().split('\n')){
 const [h,code,ss]=JSON.parse(line);
 for(const [i,n,v]of ss){
   const k=h+':'+i,A=W.get(k);if(!A)continue;
   W.delete(k);
   assert(n.endsWith('-ResolvedFeatures'));
   const b=Buffer.from(v,'base64'),start=b.readUInt32LE(0);
   assert(start<32767&&u(b,2)!==65535);
   const typed=new Map(),types=[];
   for(const name of marks){
      const marker=literal(name);
      for(let p=b.indexOf(marker);p>=0;p=b.indexOf(marker,p+1)){
         const c=countAt(b,p+marker.length);
         if(!c)continue;
         const T=parseRefs(b,c[1],c[0]);
         if(!T){types.push([p,name,c[0],null]);continue;}
         types.push([p,name,c[0],T[1]]);
         typed.set(c[1]+':'+T[1],[name,p,c[0]]);
      }
   }
   const scopes=[];
   const published=new Set(A.map(q=>q[3]-2));

   for(const [,,c,a,z,ct,end,footer,s0,l0,rawHash]of A){
     assert(code===c&&d(b.subarray(a-2,end))===rawHash);
     const decoded=parseRefs(b,a-2,ct);assert(decoded&&decoded[1]===end&&decoded[0][0]===0);
     const words=decoded[0].slice(1);
     const ownGUID=context(b,a-2,end,ct);assert(ownGUID);
     const width=end-(a-2);
     const earlierNull=occurrences(b,a-2,b.subarray(a-2,end),typed).map(([p,list])=>{
        const other=context(b,p,p+width,ct);
        return [p,list,published.has(p),Boolean(other),other===ownGUID];
     });
     const earlierNonnull=occurrences(b,a-2,b.subarray(a,end),typed);
     scopes.push({a,end,z,count:ct,belowStart:words.filter(x=>x<start).length,
      earlierNull,earlierNonnull});
   }
   proof.push({h,i,code,start,rfSHA256:d(b),typedLists:types,scopes});
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(proof.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i)));
