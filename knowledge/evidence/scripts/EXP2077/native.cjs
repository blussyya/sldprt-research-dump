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
for(const r of JSON.parse(fs.readFileSync(INPUT)).rows.filter(r=>r.gaps.length))Q.set(r.h,[...(Q.get(r.h)??[]),r]);
const out=[];
function atoms(nodes,F){
  const N=new Map(nodes.map(n=>[n.index,n])),out=new Map();
  for(const n of nodes){
    if(n.type!==14)continue;
    const g=N.get(n.values.surface);
    if(g?.type!==50)continue;
    assert.equal(F(n,'surface'),g.index);
    const point=F(g,'pvec'),normal=F(g,'normal'),xaxis=F(g,'x_axis');
    assert.equal(point.length,3);
    assert.equal(normal.length,3);
    assert.equal(xaxis.length,3);
    out.set(n.index,{point,normal,xaxis,keys:[]});
  }
  for(const n of nodes){
    if(n.type!==81)continue;
    const o=out.get(n.values.owner);
    if(!o)continue;
    const d=N.get(n.values.definition),id=N.get(d?.values.identifier);
    if(d?.type!==80||id?.type!==79||id.values.string!=='FACE_ID_2001')continue;
    assert.equal(F(id,'string'),'FACE_ID_2001');
    assert.equal(F(n,'owner'),n.values.owner);
    assert.equal(F(n,'definition'),d.index);
    assert.equal(F(d,'identifier'),id.index);
    const v=N.get(F(n,'fields')[2]);
    if(v?.type!==82)continue;
    const w=F(v,'values');
    if(w.length>=5)o.keys.push(w[1]);
  }
  const points=nodes.filter(n=>n.type===29).map(n=>[n.index,F(n,'pvec')]);
  const links=[];
  for(const f of nodes){
    if(f.type!==17)continue;
    const v=N.get(f.values.vertex),loop=N.get(f.values.loop),edge=N.get(f.values.edge);
    if(v?.type!==18||loop?.type!==16||edge?.type!==15)continue;
    if(!(edge.values.fin===f.index||edge.values.fin===f.values.other))continue;
    if(N.get(v.values.point)?.type!==29||!out.has(loop.values.face))continue;
    assert.equal(F(f,'vertex'),v.index);assert.equal(F(f,'loop'),loop.index);
    assert.equal(F(v,'point'),v.values.point);assert.equal(F(loop,'face'),loop.values.face);
    links.push([v.values.point,v.index,loop.values.face,f.index]);
  }
  return {planes:[...out],points,links};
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
      saved.push([s.id,s.header[4]===1,[...v.values()].filter(x=>[14,15,16,17,18,29,50,79,80,81,82].includes(x.type))]);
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
    const q=r.q;
    assert.equal(b.subarray(r.p+6,q).toString(),'moAbsoluteRefPlnData_c');
    function vector(at){return [0,8,16].map(j=>b.readDoubleLE(at+j));}
    const point=vector(q),normal=vector(q+24),xaxis=[0,24,48].map(k=>b.readDoubleLE(q+49+k));
    if(!cache.has(cfg))cache.set(cfg,present(cfg,A));
    const t=cache.get(cfg),summary={};
    const inc=(k,n=1)=>{summary[k]=(summary[k]??0)+n};
    const same=(u,v)=>u.every((x,i)=>Object.is(x,v[i]));
    const shifted=[-4,-2,2,4].map(x=>vector(q+x));
    const j=normal.findIndex(x=>Math.abs(x)===1);
    assert(j>=0&&normal.every((x,k)=>k===j||x===0));
    const rows=[];
    for(const [part,stage,fork,source,{planes,points,links}]of t.native){
       inc(stage===null?'primaryStates':fork?'forkStates':'mainHistoryStates');
       inc('points',points.length);
       const pointHits=points.filter(([,p])=>same(p,point));
       inc('matchesExactPoint',pointHits.length);
       inc('shiftedPointMatches',points.filter(([,p])=>shifted.some(q=>same(p,q))).length);
       const ids=new Set(pointHits.map(([i])=>i));
       const coplanarIds=new Set(planes.filter(([,p])=>normal.every((x,k)=>x===p.normal[k])||normal.every((x,k)=>x===-p.normal[k]))
          .filter(([,p])=>point[j]===p.point[j]).map(([i])=>i));
       const attached=links.filter(([p,v,f,n])=>ids.has(p)&&coplanarIds.has(f));
       inc('pointCoplanarFINLinks',attached.length);
       if(pointHits.length)rows.push([part,stage,fork,source,'POINT',pointHits.map(([i])=>i),attached]);
       for(const [face,p]of planes){
         inc('planes');
         const owner=p.keys.includes(r.anchors[0]),next=p.keys.includes(r.anchors[1]);
         if(owner)inc('precedingOwnerPlanes');
         if(next)inc('followingOwnerPlanes');
         if(!normal.every((x,k)=>x===p.normal[k])&&!normal.every((x,k)=>x===-p.normal[k]))continue;
         inc('matchesExactNormal');
         if(point[j]!==p.point[j])continue;
         inc('coplanarCardinalPoint');
         inc('precedingOwnerCoplanar',+owner);
         inc('followingOwnerCoplanar',+next);
         if(!same(point,p.point))continue;
         inc('matchesExactOriginAndNormal');
         const x=same(xaxis,p.xaxis);
         inc('matchesExactOriginNormalAndAxis',+x);
         inc('previousOwnerExactOriginNormal',+owner);
         inc('nextOwnerExactOriginNormal',+next);
         rows.push([part,stage,fork,source,face,owner,next,x]);
       }
    }
    out.push({h,i:r.i,cfg,code:r.c,at:q,streamDigest:t.streamDigest??null,
              primaryScope:t.status,summary,rows});
  }
}
assert.equal(Q.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.at-b.at)));
