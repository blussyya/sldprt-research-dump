'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const [R,S,O,N,IN]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S),{delta}=require(S+'/EXP659/delta_with_forks.cjs');
const sha=b=>createHash('sha256').update(b).digest('hex'),G=Buffer.from(P.GUID);
const scope=JSON.parse(fs.readFileSync(IN)),W=new Map(scope.rows.map(x=>[x.h,x]));
const codec={inflate:b=>{const r=z.inflateSync(b,{info:true,maxOutputLength:128<<20});assert.equal(r.engine.bytesWritten,b.length);return r.buffer;},inflateRaw:z.inflateRawSync};
const inputs={},raws=[];
for(const [group,root] of [['original',O],['net',N]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const full=p.join(root,f),raw=fs.readFileSync(full),h=sha(raw),q=W.get(h);
 if(!q||q.group!==group)continue;W.delete(h);
 const A=L.archive(raw);assert.equal(A.code,q.code);
 const blob=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
 inputs[h]={code:A.code,cmgr:blob('CMgr'),header:blob('CMgrHdr2')};
 raws.push({h,q,full});
}
assert.equal(W.size,0);
const meta=JSON.parse(execFileSync('python',['-B',p.join(S,'EXP1284/check_cmgr_rows.py'),S],{input:JSON.stringify(inputs),maxBuffer:8<<20}));
function native(bytes){
 const g=X.parse(bytes,true);
 return g.terminated&&!g.error&&g.total===g.consumed?g:null;
}
function chain(N,i,type,next,prev=null){
 const seen=new Set(),r=[]; let last=0;
 while(i){
  const x=N.get(i);
  if(!x||x.type!==type||seen.has(i)||prev&&x.values[prev]!==last)return null;
  seen.add(i);r.push(x);last=i;i=x.values[next];
 }
 return r;
}
function bodyData(nodes,ordinary){
 const N=new Map(nodes.map(n=>[n.index,n]));
 const b=nodes.filter(x=>x.type===12),worlds=nodes.filter(x=>x.type===101);
 const list=worlds.length===1?chain(N,worlds[0].values.body,12,'next','previous'):null;
 const world=worlds.length===1?{root:worlds[0].values.body,allBodiesOwned:!!list&&list.length===b.length&&list.every(x=>x.values.owner===worlds[0].index)}:null;
 const all=L.bodies({nodes});
 const allF=nodes.filter(n=>n.type===14);
 const out=b.map(o=>{
  const d=all.find(r=>r.ptr===o.index),reg=chain(N,o.values.region,19,'next','previous'),F=new Set(),front=new Set();
  let owned=!!reg?.length&&reg.every(r=>r.values.body===o.index);
  if(owned)for(const r of reg){
   const shell=chain(N,r.values.shell,13,'next');
   if(!shell?.length||shell.some(s=>s.values.region!==r.index||s.values.body&&s.values.body!==o.index)){owned=false;break;}
   for(const sh of shell)for(const [head,next,prev,role,set] of [['face','next','previous','shell',F],['front_face','next_front','previous_front','front_shell',front]]){
    const a=chain(N,sh.values[head],14,next,prev);
    if(!a||a.some(f=>f.values[role]!==sh.index)){owned=false;continue;}
    a.forEach(f=>set.add(f.index));
   }
  }
  const faceCount=new Set([...F,...front]).size;
  return {id:o.index,kind:d.type,member:d.member,ambiguous:d.ambiguousMember,atom:d.atom,modifier:d.modifier,
    faceCount,reportFaces:d.faces,ownerComplete:owned,
    enclosureTopologyCandidate:owned&&faceCount>0,worldMember:!!list?.some(x=>x.index===o.index),bodyCount:b.length};
 });
 return {world,nodes:nodes.length,bodies:out,faceCount:allF.length};
}
function parseLocal(data){
 const out=[];
 for(let i=data.indexOf(G);i>=4;i=data.indexOf(G,i+1)){
  const z=i+data.readUInt32LE(i-4);
  if(z>data.length||z<=i)continue;
  const p=P.sections(data.subarray(0,z),i-4,codec);
  if(p.error||p.out.length!==1||!['plain','partition'].includes(p.out[0].kind))continue;
  const bytes=Buffer.from(p.out[0].body),g=native(bytes);
  out.push({at:i-4,end:z,digest:sha(bytes),version:g?.header.schema??null,
    refusal:!g,scope:g?bodyData(g.nodes,false):null});
 }
 assert(out.every((x,j)=>!j||x.at>=out[j-1].end));
 return out;
}
const detail=[];
for(const {h,q,full} of raws){
 const a=L.archive(fs.readFileSync(full));
 const A={...a,names:a.names.filter(n=>!/-GhostPartition$/i.test(n))};
 const sel=L.select(A,meta[h]);assert.deepEqual(sel,q.sel);
 const cfg=sel.selected;
 const short=cfg===0?'(?:Config-0-)?':'Config-'+cfg+'-';
 const pp=A.names.filter(n=>new RegExp('^(?:Contents/)?'+short+'Partition$','i').test(n));
 const ln=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n));
 assert(pp.length<=1&&ln.length<=1);
 const stamp=A.exact('ModelStamps')?A.read(A.exact('ModelStamps')):null;
 const cfgProof={headerSelector:sel.matching.length===1&&sel.matching[0]===cfg,
  flagSelector:sel.active.length===1&&sel.active[0]===cfg,
  stampSelector:sel.stamps.length===1&&sel.stamps[0]===cfg,rosterNamesAgree:meta[h].headerAndManagerNamesAgree,
  metadata:[...['header','cmgr'].map(k=>inputs[h][k]?sha(Buffer.from(inputs[h][k],'base64')):null),stamp?sha(stamp):null]};
 const raw=pp.length?A.read(pp[0]):null,Lb=ln.length?A.read(ln[0]):null,local=Lb?parseLocal(Lb):[];
 const states=[],sources=[];
 let baseKind=pp.length?'partition':'noPrimaryStream';
 if(raw){
  const s=P.sections(raw,0,codec);assert(!s.error);
  for(const [j,t]of s.out.entries()){
   if(t.kind!=='partition')continue;
   const bytes=Buffer.from(t.body),g=native(bytes);
   assert(g);
   const ww=g.nodes.filter(n=>n.type===101);assert.equal(ww.length,1);
   const v=g.spans.find(x=>x.node===ww[0].index&&x.label==='WORLD.body');
   assert(v?.kind==='p'&&v.end-v.start===2&&v.value===0);
   assert.equal(g.header.littleEndian?bytes.readInt16LE(v.start):bytes.readInt16BE(v.start),1);
   sources.push({section:t.start,digest:sha(bytes),worldBodyNullSpan:[v.start,v.end],scope:bodyData(g.nodes,true)});
   if(s.out[j+1]?.kind!=='deltas')continue;
   const d=Buffer.from(s.out[j+1].body),hist=[];
   const r=delta(d,{bytes,parsed:g},X,(step,live)=>{
    hist.push({id:step.id,fork:step.header[4]!==0,scope:bodyData([...live.values()],true)});
   });
   const guarded=!r.error&&r.covered===d.length&&!Object.keys(r.mismatch??{}).length;
   states.push({section:s.out[j+1].start,digest:sha(d),guarded,steps:guarded?hist:[],diagnosticCount:hist.length});
  }
 }
 if(raw)assert(sources.length>=1);
 detail.push({h,group:q.group,code:q.code,cfg,sel:sel.why,cfgProof,baseKind,canonical:pp[0]?.endsWith('Config-'+cfg+'-Partition')??false,
  primaryDigest:raw?sha(raw):null,localDigest:Lb?sha(Lb):null,sources,states,local});
}
console.log(JSON.stringify({screen:scope.screen,basis:scope.basis,rows:detail.sort((a,b)=>a.h.localeCompare(b.h))}));
