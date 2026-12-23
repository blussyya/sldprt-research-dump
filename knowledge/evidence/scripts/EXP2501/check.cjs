'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const W=path.resolve(process.argv[1]),S=W+'/research/knowledge/evidence/scripts',R=W+'/reader-7fc7a2e',O=W+'/research';
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),{delta}=require(S+'/EXP659/delta_with_forks.cjs');
const C=JSON.parse(execFileSync('xz',['-dc',S+'/EXP1448/checked.json.xz'],{maxBuffer:64<<20})).rows;
const H=JSON.parse(execFileSync('xz',['-dc',S+'/EXP2271/original.json.xz'],{maxBuffer:64<<20}));
const selection=new Map(C.filter(r=>r.group==='original').map(r=>[r.h,r.sel]));
const wanted=new Map(H.map(q=>[q.h,q])),found=[],meta={};
const sha=b=>createHash('sha256').update(b).digest('hex');
for(const f of fs.readdirSync(O,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const file=path.join(O,f),raw=fs.readFileSync(file),h=sha(raw),q=wanted.get(h);
 if(!q)continue;
 wanted.delete(h);const A=L.archive(raw);
 assert.equal(A.code,q.code);
 function blob(k){const n=A.exact(k);return n?A.read(n).toString('base64'):null}
 meta[h]={code:A.code,cmgr:blob('CMgr'),header:blob('CMgrHdr2')};found.push([file,q]);
}
assert.equal(wanted.size,0);
const M=JSON.parse(execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{input:JSON.stringify(meta),maxBuffer:64<<20}));
const codec={inflate:b=>{const r=z.inflateSync(b,{info:true,maxOutputLength:128<<20});assert.equal(r.engine.bytesWritten,b.length);return r.buffer;},inflateRaw:z.inflateRawSync};
const rows=[];

for(const [file,q] of found){
 const a=L.archive(fs.readFileSync(file)),A={...a,names:a.names.filter(n=>!/-GhostPartition$/i.test(n))},sel=L.select(A,M[q.h]);
 assert.deepEqual(sel,selection.get(q.h));assert.equal(sel.selected,q.config);
 const pp=A.names.filter(n=>new RegExp('^(?:Contents/)?'+(q.config===0?'(?:Config-0-)?':'Config-'+q.config+'-')+'Partition$','i').test(n));
 assert.equal(pp.length,1);
 const raw=A.read(pp[0]);assert.equal(sha(raw),q.streamDigest);
 const s=P.sections(raw,0,codec);assert(!s.error&&s.out[0].kind==='partition');
 if(s.out[1]?.kind!=='deltas'){rows.push({h:q.h,code:q.code,cfg:q.config,status:'no following delta'});continue;}
 const bytes=Buffer.from(s.out[0].body),d=Buffer.from(s.out[1].body);
 assert.equal(sha(bytes),q.digest);
 const g=X.parse(bytes,true);
 assert(g.terminated&&!g.error&&g.total===g.consumed);
 const ws=g.nodes.filter(n=>n.name==='WORLD');assert.equal(ws.length,1);const world=ws[0];
 const r=new X.Reader(d,true);r.header();const start=r.p;assert.equal(r.num('n'),3);assert.equal(r.byte(),255);
 const rootAt=r.p,root=r.ptr(),rootEnd=r.p,firstAt=r.p,first=r.ptr(),firstEnd=r.p,wordAt=r.p,word=r.num('d'),end=r.p;
 const baseMax=Math.max(...g.nodes.map(x=>x.index)),baseIds=new Set(g.nodes.map(x=>x.index));
 assert.equal(baseIds.size,g.nodes.length);
 const top=g.spans.find(x=>x.node===world.index&&x.label==='WORLD.highest_id'),current=g.spans.find(x=>x.node===world.index&&x.label==='WORLD.current_id');
 assert(top&&current&&top.end-top.start===4&&current.end-current.start===4);
 const rd32=(b,p,le)=>le?b.readInt32LE(p):b.readInt32BE(p);
 assert.equal(rd32(bytes,top.start,g.header.littleEndian),world.values.highest_id);
 assert.equal(rd32(bytes,current.start,g.header.littleEndian),world.values.current_id);
 assert.equal(rd32(d,wordAt,r.le),word);assert.equal(end-wordAt,4);
 function physicalPointer(at){
  assert(at+2<=d.length);
  const v=r.le?d.readInt16LE(at):d.readInt16BE(at);
  if(v===0)return null;
  if(v>0)return [v-1,2];
  assert(at+4<=d.length);
  const q=r.le?d.readInt16LE(at+2):d.readInt16BE(at+2);
  if(q<=0)return null;
  return [q*32767-v-1,4];
 }
 assert.deepEqual(physicalPointer(rootAt),[root,rootEnd-rootAt]);
 assert.deepEqual(physicalPointer(firstAt),[first,firstEnd-firstAt]);
 const shifts=[-4,-2,2,4].map(j=>[j,physicalPointer(rootAt+j)?.[0]===baseMax+1,
       physicalPointer(firstAt+j)?.[0]===root+1,rd32(d,wordAt+j,r.le)===world.values.highest_id]);
 const live=[],rr=delta(d,{bytes,parsed:g},X,(step,nodes)=>{
  const x=nodes.get(world.index);assert(x?.name==='WORLD');
  live.push([step.id,step.header[4],nodes.size,x.values.body,x.values.highest_id,x.values.current_id,nodes.has(root)]);
 });
 assert(!rr.error&&rr.covered===d.length&&!Object.keys(rr.mismatch??{}).length);
 assert.deepEqual([root,first,word],[rr.root,rr.first,rr.word]);
 assert.equal(root,baseMax+1);assert.equal(first,root+1);assert.equal(word,world.values.highest_id);
 assert(rr.stages.some(x=>x.id===first&&x.prev===0&&x.header[4]===0));

 rows.push({h:q.h,code:q.code,cfg:q.config,selector:sel.why,
  primaryDigest:sha(raw),expandedDigest:sha(bytes),deltaDigest:sha(d),
  world:[world.index,world.values.highest_id,world.values.current_id,world.values.body],baseNodes:g.nodes.length,baseMax,baseIndexGaps:baseMax-baseIds.size,highestSpan:[top.start,top.end],currentSpan:[current.start,current.end],deltaLittleEndian:r.le,shifts,
  root:[rootAt,rootEnd,root,d.subarray(rootAt,rootEnd).toString('hex')],
  first:[firstAt,firstEnd,first],word:[wordAt,end,word],
  rootTarget:g.nodes.find(n=>n.index===root)?.name??null,
  rootStage:rr.stages.some(x=>x.id===root),storedStages:rr.stages.map(x=>[x.id,x.to,x.prev,x.ins??0,x.del??0,x.repl??0]),
  live});
}
rows.sort((a,b)=>a.h.localeCompare(b.h));
assert.equal(rows.length,H.length);
const empty=JSON.parse(execFileSync('xz',['-dc',S+'/EXP2048/census.json.xz'],{maxBuffer:8<<20})).rows.filter(r=>r.group==='original');
assert.equal(empty.length,35);
const bodyless=rows.filter(r=>r.baseNodes===1&&r.world[3]===0);
assert.equal(bodyless.length,35);
const priorEmpty=new Map(empty.map(x=>[x.h,x]));
for(const r of bodyless){
 const q=priorEmpty.get(r.h);assert(q&&q.cfg===r.cfg&&q.code===r.code&&q.primaryDigest===r.primaryDigest);
 assert.equal(q.sources[0].digest,r.expandedDigest);assert.equal(q.states[0].digest,r.deltaDigest);
 assert.deepEqual(r.live.map(x=>x[0]),q.states[0].steps.map(x=>x.id));
 assert(r.live.every(x=>x[1]===0&&x[2]===1&&x[3]===0));
 assert.deepEqual(r.root.slice(2),[2,'0003']);
}
assert.equal(bodyless.reduce((n,r)=>n+r.live.length,0),310);
console.log(JSON.stringify(rows));
