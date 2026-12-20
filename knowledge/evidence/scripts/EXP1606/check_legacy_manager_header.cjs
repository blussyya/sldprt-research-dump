'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,PROOF,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const W=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.map(x=>[x.h,x]));
const noOwn=new Set(['3a1007ea','77b81e1c','ab35db15','4df87793','5f8e9db3','ceefa2a9','f8c2df35','48e3b554','118a3cb0','289756ce']);
const literal=s=>Buffer.concat([Buffer.from([255,255,1,0,s.length,0]),Buffer.from(s)]);
const H=literal('dmConfigMgrHeader_c'), row=literal('dmConfigHeader_c'), m=literal('moConfigurationMgr_c'), node=Buffer.concat([literal('moPartConfiguration_c'),literal('moNodeName_c')]);
function str(b,p,width){
  const w=b.subarray(p,p+3).equals(Buffer.from([255,254,255]))?2:1;
  if(width&&width!==w)return null;
  const a=p+(w===2?3:0), n=b[a], z=a+1+w*n;
  if(!n||n===255||z>b.length)return null;
  const name=b.toString(w===2?'utf16le':'latin1',a+1,z);
  if(/[^\x20-\x7e]/u.test(name))return null;
  return {name,z,width:w};
}
const out={seen:{},legacy:[],controls:[]};
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)), h=createHash('sha256').update(raw).digest('hex'), q=W.get(h);
 if(!q)continue;
 W.delete(h);out.seen[q.group]=(out.seen[q.group]??0)+1;
 const A=L.archive(raw);
 const old=A.exact('CMgrHdr'), newer=A.exact('CMgrHdr2'), cmgr=A.exact('CMgr'), ms=A.exact('ModelStamps');
 const ids=A.names.map(s=>s.match(/^(?:Contents\/)?Config-(\d+)(?:-(Body|Partition|LocalBodies|ModelHeader))?$/i)).filter(Boolean).map(z=>[+z[1],z[2]??'ordinary']);
 const rootLocalBodies=!!A.exact('LocalBodies');
 if(noOwn.has(h.slice(0,8)))out.controls.push({h,code:q.code,header:!!old,header2:!!newer,cmgr:!!cmgr,modelStamps:!!ms,ids,rootLocalBodies});
 if(!old)continue;
 assert.ok(cmgr && !newer);
 const ole=O.read(raw), entry=ole.entries.find(e=>e.type===2&&e.name===old);
 assert.ok(entry && /^CMgrHdr$/i.test(old));
 const b=Buffer.from(ole.stream(entry)), c=A.read(cmgr), pos=c.indexOf(node);
 assert.ok(b.subarray(0,H.length).equals(H) && b.readUInt16LE(H.length)===1 && b.subarray(H.length+2,49).equals(row));
 assert.ok(c.subarray(0,m.length).equals(m) && pos>=0 && c.indexOf(node,pos+1)<0);
 const x=str(c,pos+node.length);assert.ok(x);
 function parse(p,width){
   const r=str(b,p+4,width);
   if(p<0||!r||r.z+8!==b.length||p+4!==53||b.readUInt32LE(p)!==1)return null;
   const id=b.readUInt32LE(r.z);
   return r.name===x.name&&id===c.readUInt32LE(x.z+8)&&ids.some(j=>j[0]===id&&j[1]==='ordinary')
    ? {id,flagOffset:p,stringStart:p+4,stringEnd:r.z,nameWidth:r.width,cmgrStringStart:pos+node.length,cmgrStringEnd:x.z,postIdOpaqueBytes:4}:null;
 }
 const k=parse(49,null);assert.ok(k);
 const shifted=[];
 for(const d of [-4,-2,2,4]){
  const r=str(b,53+d);
  shifted.push(!!(r&&r.name===x.name&&r.z+8===b.length&&b.readUInt32LE(r.z)===k.id));
 }
 assert.ok(shifted.every(z=>!z));assert.equal(parse(49,k.nameWidth===1?2:1),null);
 out.legacy.push({h,code:q.code,...k,headerBytes:b.length,ids,nativeFaces:q.native?.faces??null,nativeKind:q.kind??null,shifted,wrongWidth:false});
}
assert.equal(W.size,0);
for(const rows of [out.legacy,out.controls])rows.sort((a,b)=>a.h.localeCompare(b.h));
out.seen=Object.fromEntries(Object.entries(out.seen).sort());
console.log(JSON.stringify(out,null,2));
