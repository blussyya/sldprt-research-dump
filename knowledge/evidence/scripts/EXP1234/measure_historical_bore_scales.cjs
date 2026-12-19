'use strict';
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const [root,reader,proof]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),{build}=require(reader+'/src/brep/native');
const G=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const C={},W=new Map(),seen=new Set(),rows=[],TAU=2*Math.PI;
const bump=(k,n=1)=>{C[k]=(C[k]??0)+n;};
const base=c=>c?.type==='trimmed'?base(c.basis):c;
const mod=x=>((x%TAU)+TAU)%TAU;
for(const q of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 if(!W.has(q.h))W.set(q.h,new Map());
 const s=W.get(q.h);
 if(!s.has(q.partition))s.set(q.partition,[]);
 s.get(q.partition).push(q);
}
function attributes(native){
 const N=new Map(native.nodes.map(n=>[n.index,n])),fm=new Map();
 for(const n of native.nodes){
  if(n.type!==81)continue;
  const f=N.get(n.values.owner),kind=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(f?.type!==14||kind!=='FACE_ID_2001')continue;
  const w=N.get(n.values.fields[2])?.values.values;
  const body=N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body;
  const display=f.values.section_node_id??f.values.node_id;
  if(!w||w.length<4||!body||display===undefined)continue;
  const k=body+':'+display;
  if(!fm.has(k))fm.set(k,new Set());
  fm.get(k).add(w[1]);
 }
 return fm;
}
function lengthBox(M,F){
 const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 const grow=p=>p?.forEach((v,j)=>{lo[j]=Math.min(lo[j],v);hi[j]=Math.max(hi[j],v);});
 const edges=new Set(F.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
 for(const id of edges){
  const e=M.edges.get(id);
  for(const i of e?.v??[])grow(M.vertices.get(i)?.p);
 }
 const vertex=Math.hypot(...G.sub(hi,lo));
 let omissions=0;
 for(const id of edges){
  const e=M.edges.get(id),c=base(e?.curve);
  if(c?.type==='line')continue;
  if(c?.type!=='circle'&&c?.type!=='ellipse'){omissions++;continue;}
  if(e?.v?.some(j=>j==null||!M.vertices.has(j))){omissions++;continue;}
  const Y=G.unit(G.cross(c.n,c.x)),r1=c.r??c.r1,r2=c.r??c.r2;
  const angle=x=>Math.atan2(G.dot(G.sub(x,c.c),Y)/r2,G.dot(G.sub(x,c.c),c.x)/r1);
  const a=e.v?angle(M.vertices.get(e.v[e.sameSense?0:1]).p):0;
  let width=e.v?mod(angle(M.vertices.get(e.v[e.sameSense?1:0]).p)-a):TAU;
  if(e.v?.[0]===e.v?.[1])width=TAU;
  if(width<1e-12){omissions++;continue;}
  for(let j=0;j<3;j++){
   const t=Math.atan2(r2*Y[j],r1*c.x[j]),s=Math.hypot(r1*c.x[j],r2*Y[j]);
   if(mod(t-a)<=width+1e-12)hi[j]=Math.max(hi[j],c.c[j]+s);
   if(mod(t+Math.PI-a)<=width+1e-12)lo[j]=Math.min(lo[j],c.c[j]-s);
  }
 }
 const computed=Math.hypot(...G.sub(hi,lo));
 return {vertex:Number.isFinite(vertex)&&vertex>0?vertex:null,
         boundary:!omissions&&F.every(f=>['plane','cone','cylinder'].includes(f.surface?.type))&&Number.isFinite(computed)&&computed>0?computed:null,omissions};
}
function ownersInState(M,F,body,owner){
 return M.faces.filter(x=>x.body===body&&F.get(body+':'+x.displayId)?.size===1&&F.get(body+':'+x.displayId).has(owner));
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q||seen.has(h))continue;
 seen.add(h);
 const S=P.streams(raw);
 for(const [partition,R]of Q){
  const b=S[partition];if(!b){bump('noPartition');continue;}
  const P0=P.sections(b,0).out,Q0=P0.findIndex(x=>x.kind==='partition');
  if(Q0<0){bump('noSection');continue;}
  const head=P0[Q0],bytes=Buffer.from(head.body),main=XT.parse(bytes,true);
  if(main.error){bump('badNative');continue;}
  const V=build(main),A=attributes(main),r0=[];
  const used=new Set();
  for(const q of R){
   const v=V.faces.find(f=>f.id===q.face&&f.body===q.body);
   const w=v&&A.get(v.body+':'+v.displayId);
   const ks=w?[...w]:[];
   if(v?.surface?.type!=='cylinder'||ks.length!==1){bump('unownedBore');continue;}
   if(Math.abs(v.surface.r-q.radiusMetres)>1e-9){bump('wrongRadius');continue;}
   const owner=ks[0],body=q.body;
   const ring=lengthBox(V,[v]),grp=lengthBox(V,ownersInState(V,A,body,owner)),whole=lengthBox(V,V.faces.filter(f=>f.body===body));
   r0.push({part:h,partition,body,writer:q.writer,face:q.face,owner,
         radiusMetres:q.radiusMetres,depthMetres:q.heightMetres,n:q.n,ring,primaryOwner:grp,primaryBody:whole});
   used.add(body+':'+owner);
  }
  const early=new Map(),state=[];
  const previous=P0[Q0+1];
  state.push([null,...[V,A]]);
  if(previous?.kind==='deltas'){
   const tmp=[];
   const replay=delta(Buffer.from(previous.body),{bytes,parsed:main},XT,(g,live)=>{
    if(g.header[4])return;
    const x={...main,nodes:[...live.values()]};
    tmp.push([g.id,build(x),attributes(x)]);
   });
   if(!replay.error&&!Object.keys(replay.mismatch??{}).length)state.push(...tmp);
  }
  for(const k of used){
   const [body,owner]=k.split(':').map(Number),candidates=[];
   for(let j=0;j+1<state.length;j++){
    const [g,M,A]=state[j],[u,V0,B]=state[j+1];
    const same=ownersInState(M,A,body,owner),old=ownersInState(V0,B,body,owner);
    if(!same.length||old.length||u===null)continue;
    candidates.push({group:g,priorGroup:u,firstOwner:lengthBox(M,same),firstBody:lengthBox(M,M.faces.filter(f=>f.body===body)),
                     earlierBody:lengthBox(V0,V0.faces.filter(f=>f.body===body))});
   }
   if(candidates.length===1)early.set(k,candidates[0]);
  }
  for(const q of r0){
   const e=early.get(q.body+':'+q.owner)??null;q.historical=e;
   bump('ownerRows');bump('withFeatureTransition',+Boolean(e));
   rows.push(q);
  }
 }
}
if(seen.size!==W.size)throw Error('bore fixtures missing');
console.log(JSON.stringify({counts:C,rows:rows.sort((a,b)=>a.part.localeCompare(b.part)||a.partition.localeCompare(b.partition)||a.face-b.face)}));
