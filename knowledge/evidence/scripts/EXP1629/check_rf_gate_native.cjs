'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateSync,inflateRawSync}=require('node:zlib');
const [R,S,ROOT,PROOF]=process.argv.slice(2);
const L=require(path.resolve(S,'EXP1284/native_selection.cjs')).library(path.resolve(R),path.resolve(S));
const {delta}=require(path.resolve(S,'EXP659/delta_with_forks.cjs'));
const P=require(path.resolve(R,'src/parasolid/partition')),X=require(path.resolve(R,'src/parasolid/xt'));
const q=JSON.parse(fs.readFileSync(PROOF));
const codec={inflate:inflateSync,inflateRaw:inflateRawSync};
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');
 if(h!==q.h)continue;
 const A=L.archive(raw);
 for(const cfg of q.scope){
  const literal=A.exact('Config-'+cfg+'-Partition');
  assert.ok(literal&&/^(?:Contents\/)?Config-\d+-Partition$/i.test(literal));
  const b=A.read(literal), seg=P.sections(b,0,codec);
  assert.ok(!seg.error&&seg.out[0].kind==='partition');
  const payload=Buffer.from(seg.out[0].body), head=X.parse(payload,true);
  assert.ok(!head.error&&head.terminated&&head.consumed===head.total);
  const wanted=new Map(q.rows.filter(r=>r.cfg===cfg).map(r=>[r.id,{...r,headFaces:0,prior:[],headBodyModifiers:0}]));
  function inspect(nodes,stage,fork){
   const N=new Map(nodes.map(n=>[n.index,n]));
   const B=L.bodies({nodes}), active=new Set(B.filter(r=>r.member!==0&&!r.ambiguousMember).map(r=>r.ptr));
   const ownerCounts=new Map();
   for(const n of nodes){
    if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
    const d=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
    const face=N.get(n.values.owner);
    if(!wanted.has(d[1])||face?.type!==14)continue;
    const o=N.get(face.values.shell)?.values.body??N.get(face.values.front_shell)?.values.body;
    if(!active.has(o))continue;
    const xs=ownerCounts.get(d[1])??new Set();xs.add(face.index);ownerCounts.set(d[1],xs);
   }
   for(const [id,r] of wanted){
    const matches=ownerCounts.get(id)?.size??0,body=B.filter(x=>active.has(x.ptr)&&x.modifier===id).length;
    if(stage===null){r.headFaces=matches;r.headBodyModifiers=body;}
    else if(matches||body)r.prior.push([stage,fork,matches,body]);
   }
  }
  inspect(head.nodes,null,false);
  let stages=0;
  if(seg.out[1]?.kind==='deltas'){
   const r=delta(Buffer.from(seg.out[1].body),{bytes:payload,parsed:head},X,(g,live)=>{
      stages++;inspect([...live.values()],g.id,g.header[4]!==0);
   });
   assert.ok(!r.error&&!Object.keys(r.mismatch??{}).length);
  }
  out.push({cfg,stages,mainBodyBytes:payload.length,rows:[...wanted.values()]});
 }
 break;
}
assert.equal(out.length,q.scope.length);
console.log(JSON.stringify(out));
