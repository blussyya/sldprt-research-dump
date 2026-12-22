'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
const [R,S,F]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {Reader,READ}=require(S+'/EXP079/archive.js');require(S+'/EXP079/config0.js');
Reader.prototype.skipToObject=function(){throw Error('forward scan withheld');};
Reader.prototype.objectAs=function(_,w){return this.object(w);};
READ.moRelMgr_c=()=>{throw Error('drafting layout withheld');};
const outs=[];
for(const r of JSON.parse(fs.readFileSync(S+'/EXP2159/proof.json')).filter(x=>x.rawPrimary)){
 const files=fs.readdirSync(F).filter(n=>n.startsWith(r.h)&&n.endsWith('.sldprt'));assert.equal(files.length,1);
 const raw=fs.readFileSync(path.join(F,files[0]));assert.equal(hash(raw),r.h);
 const ole=Z.isOLE2(raw)?O.read(raw):null,d=ole?ole.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const pat=/^(?:Contents\/)?Config-(\d+)(?:-ResolvedFeatures|-Partition)?$/i;
 function read(x){assert(pat.test(x.name));const b=ole?Buffer.from(ole.stream(x)):z.inflateRawSync(raw.subarray(x.dataStart,x.dataStart+x.compSize));assert.equal(b.length,x.size);if(!ole)assert.equal(Z.crc32(b),x.crc);return b;}
 const entry=d[r.i],name=entry.name.replace(/-ResolvedFeatures$/i,'');assert.equal(+pat.exec(entry.name)[1],r.cfg);
 const b=read(entry),a=r.a,doc=b.readUInt16LE(a-10),fr=b.readUInt16LE(a-12)&32767;
 const c=d.filter(x=>x.name===name);assert.equal(c.length,1);
 const cb=read(c[0]),legacy=cb.indexOf(Buffer.from('moHeader_c'));const C=new Reader(cb,legacy>=0&&legacy<40?1:2,{});C.legacy=legacy>=0&&legacy<40;
 const reason=e=>e.message.startsWith('unknown class index')?'unknown class':e.message.startsWith('no reader for')?'unknown reader':'layout refused';
 let err=null;try{C.object('ordinary root');}catch(e){err=reason(e);}
 const old=b.readUInt16LE(2)===65535,start=old?null:b.readUInt32LE(0),inherit=!err&&C.p===cb.length&&start===C.next;
 const A=new Reader(b,start??0,{});A.p=old?0:4;A.legacy=old;
 if(inherit){A.classes=new Map(C.classes);A.objects=new Map(C.objects);}
 let re=old?'no independent legacy start':null;
 if(!old)try{let count=A.count();assert(count<50000);for(let j=0;j<count&&A.p<a-16;j++)A.object('RF root');}catch(e){re=reason(e);}
 const [index,digest,[att,val,s,t]]=r.rawPrimary, pn=d[index];assert.equal(+pat.exec(pn.name)[1],r.cfg);
 const parts=P.sections(read(pn),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});assert(!parts.error&&parts.out[0].kind==='partition');
 const src=Buffer.from(parts.out[0].body),p=X.parse(src,true);assert.equal(hash(src),digest);assert(p.terminated&&p.consumed===p.total);
 const m=new Map(p.nodes.map(x=>[x.index,x])),at=m.get(att),v=m.get(val),id=m.get(m.get(at.values.definition).values.identifier);
 assert(at.type===81&&v.type===82&&id.values.string==='FACE_ID_2001'&&at.values.fields[2]===val);
 assert.equal(at.values.owner,r.hits[0][2]);assert.equal(t-s,4);assert(Buffer.from(src.subarray(s,t)).reverse().equals(b.subarray(a,a+4)));
 const face=m.get(at.values.owner);assert.equal(m.get(face.values.shell)?.values.body||m.get(face.values.front_shell)?.values.body,r.hits[0][1]);
 const controls=d.filter(x=>/-Partition$/i.test(x.name)&&pat.test(x.name));assert.equal(controls.length,1);
 const lit=Buffer.concat([Buffer.from([255,255,1,0,6,0]),Buffer.from('moFR_c')]);
 let local=0,other=0;
 for(let j=b.indexOf(lit);j>=0;j=b.indexOf(lit,j+1)){const q=j+lit.length;if(q+10>b.length)continue;const v=b.readUInt16LE(q);if(v>0&&v<32767&&b.subarray(q+2,q+10).equals(b.subarray(a-8,a))){if(v===doc)local++;else other++;}}
 outs.push({h:r.h,i:r.i,c:r.c,cfg:r.cfg,a,rfDigest:hash(b),ordinary:{stop:C.p,length:cb.length,reason:err,targetReached:doc<C.next,featureClassReached:fr<C.next,end:inherit},
  rf:{start,stop:A.p,reason:re,document:A.objects.get(doc)?.end!==undefined,featureClass:A.classes.get(fr)?.name??null},literalSameStamp:[local,other],primary:r.rawPrimary,numberedPartitions:controls.length});
}
assert.equal(outs.length,2);console.log(JSON.stringify(outs));
