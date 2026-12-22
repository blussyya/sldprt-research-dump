'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,root,PIN]=process.argv.slice(2);
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const sha=b=>createHash('sha256').update(b).digest('hex');
const p=JSON.parse(fs.readFileSync(PIN)).frames;
assert.equal(p.length,289);
const W=new Map();
for(const v of p)(W.get(v.h)??W.set(v.h,[]).get(v.h)).push(v);
assert.equal(W.size,40);
const C={inflate:b=>{const c=z.inflateSync(b,{info:true,maxOutputLength:128<<20});assert.equal(c.engine.bytesWritten,b.length);return c.buffer;},inflateRaw:z.inflateRawSync};
const G=Buffer.from(P.GUID);
const out=[];
function probe(b,g,v){
 const N=new Map(g.nodes.map(n=>[n.index,n])), spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const bodies=g.nodes.filter(n=>n.type===12);
 assert.equal(bodies.length,1);const body=bodies[0];
 const ptr=(n,k)=>{
    const s=n?spans.get(n.index+':'+n.name+'.'+k):null;
    if(!s||s.kind!=='p'||s.start===s.end)return null;
    const read=i=>g.header.littleEndian?b.readInt16LE(i):b.readInt16BE(i);
    const x=read(s.start);assert(x!==0);
    const q=x>0?x-1:read(s.start+2)*32767-x-1;
    assert(s.end-s.start===(x>0?2:4)&&n.values[k]===q);
    return q;
 };
 const tags=[], names=[];
 const counts={totalFaces:g.nodes.filter(n=>n.type===14).length};
 function add(k){counts[k]=(counts[k]??0)+1;}
 function data(a){
    return a.values.fields.map(i=>N.get(i)).filter(n=>n?.type===82).map(n=>{
       const s=spans.get(n.index+':INT_VALUES.values');
       assert(s?.kind==='d'&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===4*n.length);
       const rd=i=>g.header.littleEndian?b.readInt32LE(i):b.readInt32BE(i);
       const vals=Array.from(n.values.values);
       assert(vals.every((x,j)=>x===rd(s.start+4*j)));
       return [s.start,s.end,vals];
    });
 }
 const checkedShellRosters=new Map();
 function complete(F){
   const heads=[['shell','face','next','previous'],['front_shell','front_face','next_front','previous_front']];
   const actual=new Set();
   for(const [slot,head,next,prev]of heads){
      const H=N.get(ptr(F,slot)),R=N.get(ptr(H,'region'));if(H?.type!==13||R?.type!==19)return false;
      if(ptr(R,'body')!==body.index||![0,body.index].includes(ptr(H,'body')))return false;
      const key=H.index+':'+slot;
      if(!checkedShellRosters.has(key)){
        let x=ptr(H,head),k=0;const visited=new Set();
        while(x){const f=N.get(x);if(f?.type!==14||visited.has(x)||ptr(f,slot)!==H.index||ptr(f,prev)!==k)return false;
          visited.add(x);k=x;x=ptr(f,next);}
        checkedShellRosters.set(key,visited);
      }
      if(!checkedShellRosters.get(key).has(F.index))return false;
      actual.add(H.index);
   }
   return actual.size>0;
 }
 for(const a of g.nodes){
  if(a.type!==81)continue;
  const d=N.get(ptr(a,'definition')),id=N.get(ptr(d,'identifier')),owner=N.get(ptr(a,'owner'));
  if(d?.type!==80||id?.type!==79||!owner)continue;
  const k=Array.isArray(id.values.string)?id.values.string.join(''):id.values.string;
  if(owner.index===body.index&&['ATOM_ID_2001','BODY_IN_LIGHTWEIGHT_PERM'].includes(k)){
    const q=data(a);if(q.length===1&&q[0][2].length===1)tags.push([k,q[0][0],q[0][2][0]]);
    else add('unresolved tracked BODY attribute');
  }
  if(k!=='FACE_ID_2001'||owner.type!==14)continue;
  add('typed face name');
  const q=data(a);
  add('integer widths:'+q.map(x=>x[2].length).join('/'));
  if(q.length!==2||q[0][2].length!==5||q[1][2].length!==2)continue;
  if(!complete(owner)){add('two-word tail without confirmed FACE ownership');continue;}
  const at=q[1][0]+4,read=i=>g.header.littleEndian?b.readInt32LE(i):b.readInt32BE(i);
  const displaced=[-4,-2,2,4].map(dx=>read(at+dx));
  names.push([owner.index,a.index,q[1][0],q[1][2],q[0][2],displaced]);
 }
 const mem=tags.filter(x=>x[0]==='BODY_IN_LIGHTWEIGHT_PERM');
 const atom=tags.filter(x=>x[0]==='ATOM_ID_2001');
 return {h:v.h,cfg:v.config,code:v.code,slot:v.stream,frame:v.frame,expanded:v.expandedDigest,
   body:body.index,membership:mem.length===0?'absent':mem.length===1?mem[0][2]:'ambiguous',
   atom:atom.length===1?atom[0][2]:null,tags,counts,names};
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).some(c=>c==='not-a-part'||c==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,rel)),h=sha(raw),W0=W.get(h);
 if(!W0)continue;
 W.delete(h);
 const A=L.archive(raw);assert(A&&W0.every(q=>q.code===A.code));
 const ole=M.isOLE2(raw)?O.read(raw):null;
 const entries=ole?ole.entries.filter(e=>e.type===2):M.readDirectory(raw);
 const stored=new Map();
 for(const v of W0){
  const entry=entries[v.stream];assert(entry);
  const names=ole?A.names.filter(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(n)):[entry.name];
  assert.equal(names.length,1);
  const [name]=names;
  const m=/^(?:Contents\/)?Config-(\d+)-FeatureBodies\/LocalBodies$/i.exec(name);
  assert(m&&Number(m[1])===v.config);
  if(ole)assert.equal(entry.name,'LocalBodies');
  if(!stored.has(v.stream)){
    const data=ole?Buffer.from(ole.stream(entry)):z.inflateRawSync(raw.subarray(entry.dataStart,entry.dataStart+entry.compSize));
    if(ole)assert(data.equals(A.read(name)));
    else assert(data.length===entry.size&&M.crc32(data)===entry.crc);
    stored.set(v.stream,[data,sha(data)]);
  }
  const [data,streamDigest]=stored.get(v.stream);
  assert(streamDigest===v.streamDigest);
  const [a,e]=v.offsets;
  assert(data.subarray(a+4,a+4+G.length).equals(G)&&a+4+data.readUInt32LE(a)===e);
  const u=P.sections(data.subarray(0,e),a,C);assert(!u.error&&u.out.length===1&&u.out[0].kind==='plain');
  const b=Buffer.from(u.out[0].body);
  assert(b.length===v.bytes&&sha(b)===v.expandedDigest);
  const g=X.parse(b,true);
  assert(!g.error&&g.terminated&&g.consumed===g.total);
  out.push(probe(b,g,v));
 }
}
assert(W.size===0&&out.length===289);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.cfg-b.cfg||a.frame-b.frame)));
