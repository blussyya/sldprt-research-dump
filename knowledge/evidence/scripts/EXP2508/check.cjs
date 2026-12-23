'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const W=path.resolve(process.argv[1]),mode=process.argv[2],S=W+'/research/knowledge/evidence/scripts',R=W+'/reader-7fc7a2e',O=W+(mode==='net'?'/net-source/parts':'/research');
assert(['net','original'].includes(mode));
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const C=JSON.parse(execFileSync('xz',['-dc',S+'/EXP1448/checked.json.xz'],{maxBuffer:64<<20})).rows;
const full=JSON.parse(execFileSync('xz',['-dc',S+'/EXP2271/'+mode+'.json.xz'],{maxBuffer:64<<20})).sort((a,b)=>a.h.localeCompare(b.h));
const batch=Number(process.argv[3]);assert.equal(full.length,mode==='net'?1000:214);assert(Number.isInteger(batch)&&batch>=0&&batch<(mode==='net'?4:1));const H=mode==='net'?full.slice(batch*250,(batch+1)*250):full;
const selection=new Map(C.filter(r=>r.group===mode).map(r=>[r.h,r.sel]));
const wanted=new Map(H.map(q=>[q.h,q])),found=[],meta={};
const sha=b=>createHash('sha256').update(b).digest('hex');
const originalDelta=fs.readFileSync(S+'/EXP659/delta_with_forks.cjs','utf8');assert.equal(sha(Buffer.from(originalDelta)),'70621b44ddc33fc362a4202c177027735b1861ecf69d72641ced663cb38ecc1c');
const key='changes.set(id,{ins,del,repl});';assert.equal(originalDelta.split(key).length,2);
const inject='(rows.indexAudit??=[]).push({id,ins:ins.map(x=>[x.index,x.type]),del:del.map(x=>[x.index,x.type]),repl:repl.map(x=>[x.index,x.type])});\n'+key;
const tagAnchor='      stage.live=next.size;';
assert.equal(originalDelta.split(tagAnchor).length,2);
const tagInsert=`
      const typeCounts=rows.tagTypeCounts??={},relationCounts=rows.tagRelationCounts??={},firstExamples=rows.tagExamples??={};
      const baseSet=rows._baseSet??=new Set(prev.parsed.nodes.map(x=>x.index)),targetCounts=rows.tagTargetCounts??={},targetExamples=rows.tagTargetExamples??={},fieldTargetCounts=rows.fieldTargetCounts??={},targetMasks=rows._targetMasks??=new Map();
      function bumpTag(o,k){o[k]=(o[k]??0)+1;}
      for(const [kind,records]of [['insert',ins],['rewrite',repl]])for(const v of records){
       for(const [field,tags]of Object.entries(v.pointerTags)){
        const val=v.values[field],refs=Array.isArray(val)?val:[val];assert.equal(refs.length,tags.length);
        for(let i=0;i<refs.length;i++){
         const ref=refs[i],tag=tags[i],relation=!ref?'null':added.has(ref)?'inserted':changed.has(ref)?'rewritten':'unchanged';
         const scope=!ref?'null':baseSet.has(ref)?'base':'delta';
         if(ref)assert(next.has(ref));
         const [pointerAt,tagAt,rawRef,rawTag]=v.pointerSites[field][i];assert.equal(rawRef,ref);assert.equal(rawTag,tag);assert.equal(b[tagAt],tag);
         const word=b.readInt16BE(pointerAt);assert(word!==0);
         const decoded=word>0?word-1:b.readInt16BE(pointerAt+2)*32767-word-1;
         assert.equal(decoded,ref);assert.equal(tagAt-pointerAt,word>0?2:4);
         const target=ref?next.get(ref):null,tname=target?target.name:'NULL',tn=target?target.type:0;
         bumpTag(targetCounts,[tn,tname,tag].join(':'));
         bumpTag(fieldTargetCounts,[v.name+'.'+field,tn,tname,tag].join(':'));
         const sample=[stage.id,v.index,v.name,field,i,ref,tn,tname,pointerAt,tagAt,tag];
         (rows._tagHash??=require('node:crypto').createHash('sha256')).update(JSON.stringify(sample)+'\\n');
         const tk=[tn,tname,tag].join(':');if(!targetExamples[tk])targetExamples[tk]=sample;
         if(ref){
          const mask=targetMasks.get(ref)??{type:tn,mask:0,examples:[null,null]};
          assert.equal(mask.type,tn);mask.mask|=1<<tag;mask.examples[tag]??=sample;targetMasks.set(ref,mask);
         }
         const role=[kind,relation,scope,tag].join(':');
         bumpTag(relationCounts,role);bumpTag(typeCounts,[v.name+'.'+field,relation,tag].join(':'));
         if(!firstExamples[role])firstExamples[role]=[stage.id,v.index,v.name,field,i,ref,tag];
        }
       }
      }
`+tagAnchor;
const tagSiteKey='const ref=ptr(), tag=i.byte();';
const tagMapKey='const refs=[], fields=[],values={},pointerTags={};';
const tagReturnKey='return {index,type:t,name:e.name,length:len,refs,values,pointerTags,start:at,end:i.p,';
for(const k of [tagSiteKey,tagMapKey,tagReturnKey])assert.equal(originalDelta.split(k).length,2);
const tagSiteInject="const pointerAt=i.p,ref=ptr(),tagAt=i.p,tag=i.byte();(pointerSites[x.name]??=[]).push([pointerAt,tagAt,ref,tag]);";
let patched=originalDelta.replace(key,()=>inject).replace(tagAnchor,()=>tagInsert).replace(tagMapKey,()=>tagMapKey.slice(0,-1)+',pointerSites={};').replace(tagSiteKey,()=>tagSiteInject).replace(tagReturnKey,()=>tagReturnKey.replace('pointerTags,','pointerTags,pointerSites,'));
const mod={exports:{}};new Function('require','module',patched)(require,mod);const {delta}=mod.exports;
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
const rows=[],stageProofs=[],namespace=[],tagProof=[];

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
 const baseMax=g.nodes.reduce((m,x)=>Math.max(m,x.index),0),baseIds=new Set(g.nodes.map(x=>x.index));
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
 const roles=[root===baseMax+1,first===root+1,word===world.values.highest_id];
 assert(rr.stages.some(x=>x.id===first&&x.prev===0&&x.header[4]===0));
 const stages=[],mainStages=[],byStage=new Map(rr.stages.map(x=>[x.id,x])),seenStages=new Set();
 for(let i=0;i<rr.stages.length;i++){
  const st=rr.stages[i];
  let p=st.p;const start=p;assert.equal(d.readInt16BE(p),4);p+=2;
  if(!i){assert.equal(d[p],255);p++;}
  for(const q of [st.id,st.to,st.prev,...st.extra]){
   const pair=physicalPointer(p);assert(pair&&pair[0]===q);p+=pair[1];
  }
  const headerAt=p,decoded=[0,4,8,12].map(j=>rd32(d,p+j,r.le));
  decoded.push(d[p+16],rd32(d,p+17,r.le));assert.deepEqual(decoded,st.header);p+=21;
  const row={id:st.id,to:st.to,prev:st.prev,extra:st.extra,header:[headerAt,p],values:decoded,recordStart:start};
  if(st.to){
   let a=st.removalOffset,count=0;
   while(d.readInt16BE(a)!==1){const pair=physicalPointer(a);assert(pair&&pair[0]>0);a+=pair[1];assert(d.readInt16BE(a)>1);a+=2;count++;}
   assert.equal(count,st.del);a+=2;
   const word=rd32(d,a,r.le);assert.equal(word,st.word);
   const [n0,n1]=st.header,reverse=st.header[4]===1;
   row.census=[st.ins,st.del,st.repl];row.replacementWord=[a,a+4,word];
   row.orientedCountExcess=[n0-(reverse?st.ins:st.del),n1-(reverse?st.del:st.ins),word-st.repl];
   // The observed Original inequalities are tests here, not parsing predicates.
  }else{
   assert.deepEqual(row.values,[0,0,0,0,0,1]);
  }
  stages.push(row);
 }
 const physicalStage=new Map(stages.map(x=>[x.id,x]));
 for(let id=first;id;id=byStage.get(id).to){
  assert(!seenStages.has(id));seenStages.add(id);const n=physicalStage.get(id);
  assert(n.values[4]===0);mainStages.push([id,n.values[5]]);
 }
 const uniqueCurrent=mainStages.length===new Set(mainStages.map(x=>x[1])).size;
 const firstStage=physicalStage.get(first),currentAt=firstStage.header[0]+17;
 const currentMatch=firstStage.values[5]===world.values.current_id;
 const currentShift=[-4,-2,2,4].map(j=>[j,rd32(d,currentAt+j,r.le)===world.values.current_id]);
 const active=stages.filter(x=>x.to),terminal=stages.filter(x=>!x.to),counts=[active.filter(x=>x.values[4]===0).length,active.filter(x=>x.values[4]===1).length,terminal.length];
 const main=active.filter(x=>x.values[4]===0),fork=active.filter(x=>x.values[4]===1);
 function stats(a){return [0,1,2].map(k=>{const v=a.map(x=>x.orientedCountExcess[k]);return [v.filter(x=>x<0).length,v.filter(x=>x===0).length,v.length?Math.max(...v):null,v.length?Math.min(...v):null];});}
 const increases=[];
 for(let j=1;j<mainStages.length;j++)if(mainStages[j-1][1]<mainStages[j][1])increases.push([mainStages[j-1],mainStages[j]]);
 const rootLive=live.filter(x=>x.at(-1)).map(x=>x[0]);
 const indexRecords=rr.indexAudit??[];
 assert.equal(indexRecords.length,active.length);
 const reserved=new Set([root,...rr.stages.map(s=>s.id)]),addCount=new Map(),addTypes=new Map(),typedAll=new Set(baseIds);
 const totals=[0,0,0],collisions=[],repeated=[],baseReuse=[],afterRoot=[];
 let maxIndex=baseMax;
 const stageById=new Map(rr.stages.map(x=>[x.id,x]));
 for(const q of indexRecords){
  const st=stageById.get(q.id);assert(st&&st.to);
  assert.deepEqual([q.ins.length,q.del.length,q.repl.length],[st.ins,st.del,st.repl]);
  for(const [kind,list]of Object.entries({ins:q.ins,del:q.del,repl:q.repl})){
   const j=['ins','del','repl'].indexOf(kind);totals[j]+=list.length;
   for(const [idx,type]of list){
    assert(Number.isInteger(idx)&&idx>0);maxIndex=Math.max(maxIndex,idx);
    if(reserved.has(idx))collisions.push([q.id,kind,idx,type]);
    if(kind==='ins'){
     if(baseIds.has(idx))baseReuse.push([q.id,idx,type]);
     const previous=addCount.get(idx)??0;
     if(previous)repeated.push([q.id,idx,type,addTypes.get(idx)]);
     addCount.set(idx,previous+1);addTypes.set(idx,type);typedAll.add(idx);
    }
   }
  }
  if(q.ins.length){
   const indices=q.ins.map(x=>x[0]).sort((a,b)=>a-b);
   assert.equal(indices.length,new Set(indices).size);
   const lo=indices[0],hi=indices.at(-1),contiguous=hi-lo+1===indices.length;
   afterRoot.push([q.id,st.to,st.header[4],indices.length,lo,hi,contiguous,lo===st.to+1,lo>root]);
  }
 }
 for(const q of indexRecords)for(const [idx]of [...q.del,...q.repl])assert(typedAll.has(idx));
 const union=new Set([...typedAll,...reserved]),max=Array.from(union).reduce((a,b)=>Math.max(a,b),0);
 assert(max>=maxIndex);
 const gaps=[];let prev=0;
 for(const i of [...union].sort((a,b)=>a-b)){if(i>prev+1)gaps.push([prev+1,i]);prev=i;}
 const afterBaseGaps=gaps.reduce((n,[a,b])=>n+Math.max(0,b-Math.max(a,baseMax+1)),0);
 const missingCount=gaps.reduce((n,[a,b])=>n+b-a,0);
 assert.equal(max-union.size,missingCount);
 const countExcess=active.flatMap(x=>x.orientedCountExcess).some(x=>x>0);
 const mix=[...(rr._targetMasks??new Map())].filter(([i,v])=>v.mask===3);
 const typ=Object.entries(rr.tagTargetCounts??{}).sort((a,b)=>a[0].localeCompare(b[0]));const fields=Object.entries(rr.fieldTargetCounts??{}).sort((a,b)=>a[0].localeCompare(b[0]));
 const targetKinds=new Map();
 for(const [k,n]of typ){const [code,name,tag]=k.split(':');const id=code+':'+name;const m=targetKinds.get(id)??0;targetKinds.set(id,m|1<<Number(tag));}
 const mixedType=[...targetKinds].filter(([k,v])=>v===3).map(x=>x[0]);
 const samples=Object.fromEntries(Object.entries(rr.tagTargetExamples??{}).sort((a,b)=>a[0].localeCompare(b[0])));
 tagProof.push({h:q.h,code:q.code,cfg:q.config,sourceDigest:sha(bytes),deltaDigest:sha(d),relations:rr.tagRelationCounts??{},targets:Object.fromEntries(typ),
   targetExamples:samples,targetIdentityMixed:mix.length,mixedExamples:mix.slice(0,4),mixedType,
   fieldTargetKinds:fields.length,fieldTargetDigest:sha(Buffer.from(JSON.stringify(fields))),
   tagSiteDigest:rr._tagHash?rr._tagHash.digest('hex'):sha(Buffer.alloc(0)),oldTags:rr.tags});
 namespace.push({h:q.h,code:q.code,cfg:q.config,source:sha(bytes),deltaDigest:sha(d),
   baseNodes:baseIds.size,baseMax,root,reservedStages:rr.stages.length,
   collisionCount:collisions.length,collisions:collisions.slice(0,12),
   stageBaseCollisions:rr.stages.map(s=>s.id).filter(id=>baseIds.has(id)),
   stageRootCollision:rr.stages.some(s=>s.id===root),
   baseReuse:baseReuse.length,baseReuseSamples:baseReuse.slice(0,12),repeatInsert:repeated.length,repeatInsertSamples:repeated.slice(0,12),
   totals,uniqueInserted:addCount.size,typedUnique:typedAll.size,unionSize:union.size,unionMax:max,
   missingCount,afterBaseGaps,gaps:gaps.slice(0,20),gapsDigest:sha(Buffer.from(JSON.stringify(gaps))),
   excessWithoutPostBaseGap:countExcess&&afterBaseGaps===0,afterRoot,
   indexAuditDigest:sha(Buffer.from(JSON.stringify(indexRecords)))});
 stageProofs.push({h:q.h,code:q.code,cfg:q.config,streamDigest:q.streamDigest,expandedDigest:sha(bytes),deltaDigest:sha(d),selection:sel.why,
   world:[world.index,world.values.highest_id,world.values.current_id,world.values.body],highestSpan:[top.start,top.end],currentSpan:[current.start,current.end],
   baseNodes:baseIds.size,baseMax,root:[rootAt,rootEnd,root],first:[firstAt,firstEnd,first],highestCopy:[wordAt,end,word],roles,
   rootInBase:baseIds.has(root),rootInStage:rr.stages.some(x=>x.id===root),rootLive,rootShifts:shifts,
   firstCurrentCopy:[currentAt,currentAt+4,firstStage.values[5]],currentMatch,currentShift,uniqueCurrent,
   counts,mainCounts:stats(main),forkCounts:stats(fork),increases,
   countCounterexamples:active.filter(x=>x.orientedCountExcess.some(v=>v<0)),
   overHighest:stages.filter(x=>x.values[5]>world.values.highest_id).map(x=>[x.id,x.values[5]]),
   bodylessAll:baseIds.size===1&&world.values.body===0&&live.every(x=>x[2]===1&&x[3]===0),
   stageDigest:sha(Buffer.from(JSON.stringify(stages))),liveDigest:sha(Buffer.from(JSON.stringify(live)))});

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
stageProofs.sort((a,b)=>a.h.localeCompare(b.h));namespace.sort((a,b)=>a.h.localeCompare(b.h));
const withheld=rows.filter(x=>x.status);
assert.equal(stageProofs.length+withheld.length,H.length);assert.equal(namespace.length,stageProofs.length);
let prior;
if(mode==='original'){
 prior=sha(Buffer.from(JSON.stringify(rows)+'\n'));
 assert.equal(prior,'7fcda1824c31880c17bc0da4e61b7babf9e02792fbc674ee4f398f22f590f549');
}else{
 prior=sha(Buffer.from(JSON.stringify({batch,rows:stageProofs,withheld})+'\n'));
 assert.equal(prior,['9fe687923ffc2514801a93eae78293d873b7846a33221db72d4ebac63c90944a','5df669a0f721853a68ab7da9ae1e1380123156879970e281e12c41d9b5d1c830','78b27e959ab6e6a57115b1cacc6f31741aefc2be3191d6980caa92a60d924e47','74d27814ec6999902f54f31182c7e6e29110a074f3ef93baf618216dfed7cc64'][batch]);
}
const check=sha(Buffer.from(JSON.stringify({mode,batch,prior,rows:namespace,withheld})+'\n'));
assert.equal(check,mode==='original'?'73b0651998d1e8e1f9283619a3004fd500151c727559d585e8b42cdc5d23abb0':['1d9eabae13b61afc2616aaf09fbefe3b6f0017eb510da0791f8c4f956b0c6bd4','c5a83b422df5426c798bfadc4bf3bc642cd2d427de63d93a7e2f893af35c119b','e4ae729f25c3295f9bae93f32ab7128b72b7525f590eb44e5750c0b788a9d5dc','316a29ba996c9754d3514cafe1fa1eae92a1770fc8e3180989623c6da390eaaf'][batch]);
tagProof.sort((a,b)=>a.h.localeCompare(b.h));console.log(JSON.stringify({mode,batch,prior:check,rows:tagProof}));
