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
  const names=new Map();
  for(const n of nodes){
    if(n.type!==81)continue;
    const o=N.get(n.values.owner),d=N.get(n.values.definition),id=N.get(d?.values.identifier);
    const kind=id?.values.string;
    if(d?.type!==80||id?.type!==79||!((kind==='FACE_ID_2001' && o?.type===14)||(kind==='EDGE_ID_2001' && o?.type===15)))continue;
    assert.equal(F(n,'owner'),o.index);
    assert.equal(F(n,'definition'),d.index);
    assert.equal(F(d,'identifier'),id.index);
    assert.equal(F(id,'string'),kind);
    const vals=F(n,'fields'),v=N.get(vals[2]);
    if(v?.type!==82)continue;
    const w=F(v,'values');
    if(w.length<5)continue;
    const k=w[1]+':'+(w[2]>>>0);
    names.set(k,[...(names.get(k)??[]),[o.index,o.type,w[0],w.slice(4)]]);
  }
  return names;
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
      saved.push([s.id,s.header[4]===1,[...v.values()].filter(x=>[14,15,79,80,81,82].includes(x.type))]);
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
    assert.equal(A.code,r.c);
    const e=entries[r.i];
    const cfg=Number(e.name.match(/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i)[1]);
    assert.equal(cfg,r.cfg);
    const b=ole?Buffer.from(ole.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:128*1024*1024});
    if(!ole){assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);}
    assert.equal(sha(b),r.rfDigest);
    assert.equal(b.subarray(r.p+6,r.q).toString(),'moPLineProject_c');
    function named(p){return [b.readUInt32LE(p+8),b.readUInt32LE(p+12)];}
    const owner=named(r.a-16);
    const sources=new Map();
    for(const [p,z,peers,matching,names,shifts]of r.children){
       for(const [v,end,kind]of peers){
          assert(b.subarray(p,z).equals(b.subarray(v,v+z-p)));
          assert.equal(b.readUInt16LE(p-2),b.readUInt16LE(v-2));
          const n=named(end),k=n.join(':');
          sources.set(k, [n,kind==='moCompFace_c',n.every((x,j)=>x===owner[j])]);
       }
    }
    if(!cache.has(cfg))cache.set(cfg,present(cfg,A));
    const t=cache.get(cfg),summary={};
    const inc=(k,n=1)=>{summary[k]=(summary[k]??0)+n};
    const rows=[];
    for(const [part,stage,fork,source,names]of t.native){
       inc(stage===null?'primaryStates':fork?'forkStates':'mainHistoryStates');
       const own=names.get(owner.join(':'))??[];
       const f=own.filter(o=>o[1]===14), e=own.filter(o=>o[1]===15);
       inc('targetFaceScopeStates',+!!f.length);inc('targetEdgeScopeStates',+!!e.length);
       inc('faceOccurrences',f.length);inc('distinctSingleFaceStates',+(f.length===1));
       inc('competingFaceStates',+(f.length>1));
       inc('shiftFeatureIdControl',+(names.has((owner[0]+1)+':'+owner[1])));
       inc('shiftSavedSecondControl',+(names.has(owner[0]+':'+(owner[1]+1))));
       const others=[...sources.entries()].filter(([,v])=>!v[2]).map(([k])=>(names.get(k)??[]).length);
       inc('differentSourceNameStates',+others.some(Boolean));
       if(f.length)rows.push([part,stage,fork,source,f.map(([i,k,t])=>[i,k,t])]);
    }
    out.push({h,i:r.i,cfg,code:r.c,at:r.p,streamDigest:t.streamDigest??null,
              primaryScope:t.status,summary,rows});
  }
}
assert.equal(Q.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.at-b.at)));
