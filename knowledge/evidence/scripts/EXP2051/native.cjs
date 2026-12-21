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
for(const r of JSON.parse(fs.readFileSync(INPUT)).rows)Q.set(r.h,[...(Q.get(r.h)??[]),r]);
const out=[];
function atoms(nodes,F){
  const N=new Map(nodes.map(n=>[n.index,n]));
  const names=new Set(['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','BODY_IN_LIGHTWEIGHT_PERM']);
  const typed=new Map();
  const bodyIds=new Set(nodes.filter(n=>n.type===12).map(n=>n.index));
  for(const n of nodes){
    if(n.type!==81)continue;
    const o=N.get(n.values.owner);
    if(o?.type!==12)continue;
    const d=N.get(n.values.definition),id=N.get(d?.values.identifier);
    if(d?.type!==80||id?.type!==79||!names.has(id.values.string))continue;
    const key=F(id,'string');
    assert.equal(F(n,'owner'),o.index);
    assert.equal(F(n,'definition'),d.index);
    assert.equal(F(d,'identifier'),id.index);
    const fields=F(n,'fields');
    if(!Array.isArray(fields)||fields.filter(Boolean).length!==1)continue;
    const v=N.get(fields.find(Boolean));
    if(v?.type!==82)continue;
    const V=F(v,'values');
    if(!Array.isArray(V)||V.length!==1||!Number.isSafeInteger(V[0]))continue;
    const ownerType=F(o,'body_type');
    if(!typed.has(o.index))typed.set(o.index,{ownerType,words:new Map()});
    const row=typed.get(o.index);
    row.words.set(key,[...(row.words.get(key)??[]),V[0]]);
  }
  const hit=new Map();
  for(const [i,r] of typed){
    const a=r.words.get('ATOM_ID_2001')??[];
    if(a.length!==1)continue;
    const m=r.words.get('LAST_BODY_MODIFYING_FEATURE_ID')??[];
    const l=r.words.get('BODY_IN_LIGHTWEIGHT_PERM')??[];
    hit.set(a[0],[...(hit.get(a[0])??[]),[i,r.ownerType,m.length===1?m[0]:null,l.length===1?l[0]:null]]);
  }
  return {hit,bodyIds};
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
      saved.push([s.id,s.header[4]===1,[...v.values()].filter(x=>[12,79,80,81,82].includes(x.type))]);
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
    assert.deepEqual(r.words,[0,-4,-2,2,4].map(x=>b.readUInt32LE(r.data+13+x)));
    assert.equal(r.neighbor,b.readUInt32LE(r.data+17));
    if(!cache.has(cfg))cache.set(cfg,present(cfg,A));
    const t=cache.get(cfg),summary={};
    const inc=(k,n=1)=>{summary[k]=(summary[k]??0)+n};
    const rows=[];
    for(const [part,stage,fork,source,s]of t.native){
       inc(stage===null?'primaryStates':fork?'forkStates':'mainHistoryStates');
       const hits=s.hit.get(r.words[0])??[];
       inc('atomMatches',hits.length);
       inc('uniqueAtoms',+(hits.length===1));
       inc('ambiguousAtoms',+(hits.length>1));
       const shifts=r.words.slice(1).map(v=>s.hit.get(v)?.length??0);
       inc('shiftedAtoms',shifts.reduce((a,b)=>a+b,0));
       const neighbor=s.hit.get(r.neighbor)??[];
       inc('adjacentSecondWordAtoms',neighbor.length);
       inc('rawTransportIndexCoincidence',+s.bodyIds.has(r.words[0]));
       if(hits.length||neighbor.length||shifts.some(Boolean))rows.push([part,stage,fork,source,hits,neighbor,shifts]);
    }
    out.push({h,i:r.stream,cfg,code:r.code,data:r.data,at:r.data+13,streamDigest:t.streamDigest??null,
              primaryScope:t.status,summary,rows});
  }
}
assert.equal(Q.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.at-b.at)));
