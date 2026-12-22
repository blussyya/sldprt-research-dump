'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const G=Buffer.from(P.GUID),codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
/* physical OLE parent reader */
/* checked native frame decoder */

const spec=JSON.parse(fs.readFileSync(IN)),sha=b=>createHash('sha256').update(b).digest('hex');
const W=new Map(spec.rows.map(q=>[q[0],q])), C={}, dirRows=[], tested=[];
const tag=['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','ENT_TIME_STAMP_2001','BODY_IN_LIGHTWEIGHT_PERM'];
const bump=k=>C[k]=(C[k]??0)+1;
function inspect(x){
 const g=X.parse(x,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total);
   const N=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.filter(p=>p.node!==undefined).map(p=>[p.node+':'+p.label,p]));
   const P0=(n,k)=>spans.get(n.index+':'+n.name+'.'+k);
   const le=g.header.littleEndian, word=p=>le?x.readInt16LE(p):x.readInt16BE(p);
   function p0(position,end){
     const a=word(position),w=a<0?4:2;assert(a!==0&&position+w<=end);
     const h=w===4?word(position+2):0;assert(w===2||h>0);
     return [w===2?a-1:h*32767-a-1,w];
   }
   function ptr(n,k){
     if(!n)return;
     const a=P0(n,k);if(!a||a.end===a.start)return;
     assert(a.kind==='p'&&a.start>=n.start&&a.end<=n.end);
     const [id,w]=p0(a.start,a.end);assert.equal(w,a.end-a.start);assert.equal(id,n.values[k]);
     return N.get(id);
   }
   const B=g.nodes.filter(n=>n.name==='BODY');
   const out=[];
   for(const owner of B){
   const attrs={};
   for(const n of g.nodes){
     if(n.name!=='ATTRIBUTE'||ptr(n,'owner')!==owner)continue;
     const def=ptr(n,'definition'),id=ptr(def,'identifier');
     assert(def?.name==='ATTRIB_DEF'&&id?.name==='ATT_DEF_ID');
     const name=id.values.string;
     if(!tag.includes(name))continue;
     const s=P0(n,'fields');assert(s.kind==='p'&&Array.isArray(s.value));
     const A=[];let at=s.start;
     for(const v of s.value){const [q,w]=p0(at,s.end);assert.equal(v,q);A.push(N.get(q));at+=w;}
     assert.equal(at,s.end);
     const ins=A.filter(q=>q?.name==='INT_VALUES');assert.equal(ins.length,1);
     const v=ins[0],data=P0(v,'values');
     assert(data.kind==='d'&&data.end-data.start===4&&v.values.values.length===1);
     const value=le?x.readInt32LE(data.start):x.readInt32BE(data.start);
     assert.equal(value,v.values.values[0]);
     assert(!attrs[name]);attrs[name]=[value,data.start,data.end];
   }

   const F0=g.nodes.filter(n=>n.name==='FACE'&&['shell','front_shell'].some(k=>{
       const sh=ptr(n,k);
       return sh?.name==='SHELL'&&(ptr(sh,'body')===owner||ptr(ptr(sh,'region'),'body')===owner);
   }));
   out.push({id:owner.index,member:attrs[tag[3]]?.[0]??null,faces:F0.length,attrs});
   }
   return {bodies:out,faces:g.nodes.filter(n=>n.name==='FACE').length};
}

function redact(a){
 return a.bodies.map(({attrs,...z})=>({...z,witnesses:Object.fromEntries(Object.entries(attrs).map(([k,v])=>[k,v.slice(1)]))}));
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),r=W.get(h);
 if(!r)continue;W.delete(h);
 const [,c,cfg,priorFaces,priorRefused]=r;
 if(cfg===null){bump('noNumeric');continue;}
 bump('numeric');
 const ole=M.isOLE2(raw)?O.read(raw):null,dir=ole?ole.entries:M.readDirectory(raw);
 const e0=ole?compoundNames(raw,dir).filter(x=>x.e.type===2):dir.map(e=>({e,name:e.name}));
 const local=e0.filter(e=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(e.name));
 if(!local.length){bump('noExactLocal');continue;}
 assert.equal(local.length,1);
 bump('exactLocal');
 const p0=e0.filter(e=>{const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(e.name);return m&&Number(m[1]??0)===cfg;});
 dirRows.push({h,c,cfg,localSlot:e0.indexOf(local[0]),ordinarySlots:p0.map(e=>e0.indexOf(e)),priorFaces});
 if(!p0.length){bump('noOrdinary');continue;}
 if(p0.length>1){bump('ambiguousOrdinary');continue;}
 function read(q){
   const e=q.e;
   if(ole)return Buffer.from(ole.stream(e));
   const z0=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size,info:true});
   assert.equal(z0.engine.bytesWritten,e.compSize);assert.equal(z0.buffer.length,e.size);assert.equal(M.crc32(z0.buffer),e.crc);
   return z0.buffer;
 }
 const b=read(p0[0]);
 const firstEnd=b.length>=4?b.readUInt32LE(0)+4:0;
 const src=firstEnd>=24&&firstEnd<=b.length?P.sections(b.subarray(0,firstEnd),0,codec):{error:true};
 if(src.error||src.out[0]?.kind!=='partition'){bump('ordinaryEnvelopeRefused');continue;}
 const x=Buffer.from(src.out[0].body);
 const old=spec.primary[h];
 if(old)assert.deepEqual([cfg,e0.indexOf(p0[0]),sha(x)],old);
 const first=inspect(x),rated=first.bodies.filter(v=>v.member===1&&v.faces>0);
 if(!rated.length){bump('noOrdinaryMemberOneFaceBody');continue;}
 bump('ordinaryMemberOneFaceBody');
 const localBytes=read(local[0]),F=spec.frames[h]?.filter(([a])=>a.config===cfg);
 if(!F?.length){bump('noPinnedLocalFrames');continue;}
 const available=[];
 for(const [q,m]of F){
   assert.equal(e0.indexOf(local[0]),q.stream);
   assert.equal(sha(localBytes),q.streamDigest);
   const x=decode(localBytes,m);
   assert.equal(sha(x),q.expandedDigest);
   const v=inspect(x);
   available.push({slot:q.stream,frame:q.frame,bytes:q.bytes,expanded:q.expandedDigest,bounds:q.offsets,body:v});
 }
 const localNonempty=available.some(f=>f.body.bodies.some(b=>b.faces>0));
 if(localNonempty)bump('bothNonemptyRaw');
 if(available.some(f=>f.body.bodies.some(b=>b.faces>0&&b.member===1)))bump('bothMemberOne');
 const joins=[];
 for(const a of rated)for(const f of available)for(const b of f.body.bodies){
    if(!b.faces)continue;
    const fields=tag.slice(0,3).map(k=>a.attrs[k]&&b.attrs[k]?a.attrs[k][0]===b.attrs[k][0]:null);
    joins.push({primary:a.id,local:[f.frame,b.id],sameAtom:fields[0],sameModifier:fields[1],sameStamp:fields[2],
                membership:[a.member,b.member]});
 }
 tested.push({h,c,cfg,priorExcluded:h.startsWith('d0d61cde'),primary:{slot:e0.indexOf(p0[0]),stream:sha(b),expanded:sha(x),firstEnd,bodies:redact(first)},
              local:{slot:e0.indexOf(local[0]),stream:sha(localBytes),frames:available.map(({body,...f})=>({...f,bodies:redact(body)}))},joins});
}
assert.equal(W.size,0);
assert.equal(C.numeric,214);assert.equal(C.exactLocal,40);assert.equal(C.bothNonemptyRaw,6);assert.equal(C.bothMemberOne,1);
const unused=tested.filter(x=>!x.priorExcluded);
assert.equal(unused.length,5);
const excluded=unused.flatMap(q=>q.local.frames.flatMap(f=>f.bodies));
assert(excluded.length===7&&excluded.every(b=>b.member===0&&b.faces>0));
assert(unused.flatMap(q=>q.joins).every(r=>r.sameAtom===false&&r.sameModifier===false&&r.sameStamp===false));
console.log(JSON.stringify({counts:C,dirRows,tested}));
