'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,PROOF,OWNERS,RF]=process.argv.slice(2).map(x=>p.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex');
const owners=new Map(JSON.parse(fs.readFileSync(OWNERS)).rows.map(q=>[q.slice(0,2).concat(q[3]).join(':'),q]));
const rf=new Map(fs.readFileSync(RF,'utf8').trim().split('\n').map(l=>{const [h,c,r]=JSON.parse(l);assert.equal(r.length,1);return [h,[c,r[0][0],r[0][1],Buffer.from(r[0][2],'base64')]];}));
const by=new Map();
for(const q of JSON.parse(fs.readFileSync(PROOF)).rows){
  const a=by.get(q[0])??[];a.push(q);by.set(q[0],a);
}
function roster(N,face){
 const loops=[],fins=[],edges=[],seen=new Set();
 for(let i=face.values.loop;i;){
  const l=N.get(i); if(l?.type!==15||l.values.face!==face.index||seen.has(i))return null;
  seen.add(i);loops.push(i);
  const ring=[],used=new Set();let j=l.values.fin;
  if(!j)return null;
  while(!used.has(j)){
   const f=N.get(j),e=N.get(f?.values.edge),next=N.get(f?.values.forward);
   if(f?.type!==17||f.values.loop!==i||e?.type!==16||next?.type!==17||next.values.backward!==j)return null;
   ring.push(j);used.add(j);fins.push(j);edges.push(e.index);j=next.index;
   }
   if(j!==ring[0])return null;
   i=l.values.next;
 }
 if(!loops.length)return null;
 return {loops,fins,edges,uniqueEdges:[...new Set(edges)]};
}
const result=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw),batch=by.get(h);
 if(!batch)continue;
 by.delete(h);
 const [code,i,name,b]=rf.get(h),cfg=Number(name.match(/Config-(\d+)-ResolvedFeatures$/)[1]);
 const arc=L.archive(raw),part=arc.exact('Config-'+cfg+'-Partition');assert(part&&arc.code===code);
 const entries=arc.ole?O.read(raw).entries.filter(e=>e.type===2):M.readDirectory(raw);
 const q=arc.by.get(part),ids=entries.map((e,k)=>[(e.start??e.dataStart),e.size,k]).filter(([a,n])=>a===(q.start??q.dataStart)&&n===q.size);
 assert.equal(ids.length,1);
 const bin=arc.read(part),parts=P.sections(bin,0);assert(!parts.error);
 const want=new Map();
 for(const row of batch){
  const [,ri,c,a,g,n,end,,,,listSha]=row;
  assert(ri===i&&c===code&&b.subarray(g,g+4).toString('hex')==='fffeff24'&&sha(b.subarray(a-2,end))===listSha);
  const own=owners.get([h.slice(0,8),i,g].join(':'));assert(own&&own[5]===ids[0][2]&&own[6]===14);
  for(const v of own[10]){
   const k=v[1]+':'+v[2],w=want.get(k)??[];w.push([row,v]);want.set(k,w);
  }
 }
 for(let j=0;j<parts.out.length;j++){
  const s=parts.out[j],d=parts.out[j+1];
  if(s.kind!=='partition'||d?.kind!=='deltas'||![...want.keys()].some(k=>k.startsWith(d.start+':')))continue;
  const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
  assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
  const replay=delta(Buffer.from(d.body),{bytes,parsed},(X),(stage,N)=>{
   const k=d.start+':'+stage.id,w=want.get(k);
   if(!w)return;
   want.delete(k);
   for(const [row,v] of w){
    const [,,,,g,n]=row,at=row[3],end=row[6],ord=[];
    for(let off=at;off<end;off+=2)ord.push(b.readUInt16LE(off));
    assert.equal(ord.length,n-1);
    const [,,,,,role,ptr,node,,field,attr]=v;
    const a=N.get(attr),value=N.get(field),face=N.get(ptr);
    assert(role===14&&face?.type===14&&face.values.node_id===node&&a?.type===81&&a.values.owner===ptr&&a.values.fields.includes(field)&&value?.type===84);
    const id=N.get(N.get(a.values.definition)?.values.identifier)?.values.string;
    assert.equal(typeof id==='string'?id:id?.join(''),'SW_INTERNAL_BODY_NAME');
    const str=typeof value.values.values==='string'?[value.values.values]:Array.from(value.values.values);
    assert(str.includes(b.toString('utf16le',g+4,g+76)));
    const T=roster(N,face);
    const counts=T?Object.fromEntries(Object.entries(T).map(([n2,t])=>[n2,t.length])):null;
    const rawEqual=T?Object.keys(T).filter(n2=>JSON.stringify(T[n2])===JSON.stringify(ord)):[];
    result.push({h,i,code,cfg,at,stage:stage.id,section:d.start,face:ptr,nonNull:n-1,counts,rawIndexExact:rawEqual});
   }
  });
  assert(!replay.error&&!Object.keys(replay.mismatch??{}).length);
 }
 assert.equal(want.size,0);
}
assert.equal(by.size,0);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h)||a.at-b.at||a.stage-b.stage)));
