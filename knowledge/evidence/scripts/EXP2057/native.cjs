'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const {compileFunction}=require('node:vm');
const [R,S,ROOT,INPUT]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const sha=b=>createHash('sha256').update(b).digest('hex');
const src=fs.readFileSync(S+'/EXP2031/body.inc','utf8');
const rawFields=compileFunction(src.slice(src.indexOf('function indexWord'),src.indexOf('function bodyFacts'))+'\nreturn rawFields;',['assert'])(assert);
const Q=new Map();
for(const r of JSON.parse(fs.readFileSync(INPUT)).rows.filter(r=>r.repeatedPair))Q.set(r.h,[...(Q.get(r.h)??[]),r]);
const out=[];
function atoms(nodes,F){
  const N=new Map(nodes.map(n=>[n.index,n]));
  const faceIds=new Set(nodes.filter(n=>n.type===14).map(n=>n.index));
  const hit=new Map(), saved=new Map();
  const add=(m,k,v)=>{if(Number.isInteger(k))m.set(k,[...(m.get(k)??[]),v]);};
  for(const n of nodes){
    if(n.type===14 && n.values.node_id!=null)add(saved,F(n,'node_id'),n.index);
    if(n.type!==81)continue;
    const o=N.get(n.values.owner);
    if(o?.type!==14)continue;
    const d=N.get(n.values.definition),id=N.get(d?.values.identifier);
    if(d?.type!==80||id?.type!==79||id.values.string!=='FACE_ID_2001')continue;
    assert.equal(F(id,'string'),'FACE_ID_2001');
    assert.equal(F(n,'owner'),o.index);
    assert.equal(F(n,'definition'),d.index);
    assert.equal(F(d,'identifier'),id.index);
    const fields=F(n,'fields');
    for(const j of fields){
      const v=N.get(j);
      if(v?.type!==82)continue;
      const w=F(v,'values');
      for(const [i,k]of w.entries())add(hit,k,[o.index,i,w.length]);
    }
  }
  return {hit,saved,faceIds};
}
function present(cfg,A){
  const names=A.names.filter(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===cfg;
  });
  if(names.length!==1)return {status:'noUniqueSameNumberedOrdinaryPartition',native:[]};
  const stream=A.read(names[0]),p=P.sections(stream,0,codec);
  if(p.error)return {status:'unreadableOrdinaryFraming',native:[]};
  const status=[],native=[];
  for(const [j,s]of p.out.entries()){
    if(s.kind!=='partition')continue;
    const raw=Buffer.from(s.body),g=X.parse(raw,true);
    if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
      status.push([j,'incompleteNativeTransmit']);continue;
    }
    native.push([j,null,false,sha(raw),atoms(g.nodes,rawFields(raw,g))]);
    if(p.out[j+1]?.kind!=='deltas'){
      status.push([j,'noDeltaSection']);continue;
    }
    const t=Buffer.from(p.out[j+1].body),saved=[];
    process.env.DETAIL='1';delete process.env.FORK_POST;
    const d=delta(t,{bytes:raw,parsed:g},X,(s,v)=>{
      saved.push([s.id,s.header[4]===1,[...v.values()].filter(x=>[14,79,80,81,82].includes(x.type))]);
    });
    if(d.error||d.covered!==t.length||Object.keys(d.mismatch??{}).length){
      status.push([j,'unprovedDeltaConsumption']);continue;
    }
    const F=rawFields(raw,g,t,d.spans),digest=sha(t);
    for(const [k,f,nn]of saved)native.push([j,k,f,digest,atoms(nn,F)]);
    status.push([j,'completeDeltaReplay',saved.length]);
  }
  return {status,native,streamDigest:sha(stream)};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),rr=Q.get(h);
  if(!rr)continue;
  Q.delete(h);
  const A=L.archive(raw),ole=M.isOLE2(raw)?O.read(raw):null;
  const entries=ole?ole.entries.filter(e=>e.type===2):M.readDirectory(raw),cache=new Map();
  for(const r of rr){
    assert.equal(A.code,r.code);
    const e=entries[r.stream];
    const cfg=Number(e.name.match(/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i)[1]);
    assert.equal(cfg,r.cfg);
    const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:128*1024*1024});
    if(!ole){assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);}
    assert.equal(sha(b),r.rfDigest);
    const q=r.data;
    assert.equal(b.subarray(r.start+6,q).toString(),'moDelFaceData_c');
    const repeated=b.readUInt32LE(q+19);
    assert.equal(repeated,b.readUInt32LE(q+23));
    const test=[19,23,15,17,21,25,27].map(d=>b.readUInt32LE(q+d));
    if(!cache.has(cfg))cache.set(cfg,present(cfg,A));
    const t=cache.get(cfg),summary={};
    const inc=(k,n=1)=>{summary[k]=(summary[k]??0)+n};
    const rows=[];
    for(const [part,stage,fork,source,s]of t.native){
       inc(stage===null?'primaryStates':fork?'forkStates':'mainHistoryStates');
       for(const [k,n] of test.entries()){
         const hits=s.hit.get(n)??[],saved=s.saved.get(n)??[];
         const direct=+s.faceIds.has(n);
         inc('faceNameWordMatches'+k,hits.length);
         inc('faceNodeIdMatches'+k,saved.length);
         inc('transportIndexMatches'+k,direct);
         if(k===0&&(hits.length||saved.length||direct))rows.push([part,stage,fork,source,hits,saved,direct]);
       }
    }
    out.push({h,i:r.stream,cfg,code:r.code,data:r.data,at:r.data+19,streamDigest:t.streamDigest??null,
              primaryScope:t.status,summary,rows});
  }
}
assert.equal(Q.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.at-b.at)));
