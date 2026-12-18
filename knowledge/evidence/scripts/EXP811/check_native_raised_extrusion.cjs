'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,expected]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_raised_extrusion.py'),root,maps,expected,'-']));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const sub=(a,b)=>a.map((v,k)=>v-b[k]),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0),dist=(a,b)=>Math.hypot(...sub(a,b));
const around=P=>P.map((a,j)=>[a,P[(j+1)%P.length]]);
const xyz=(P,Y)=>P.map(([x,z])=>[x,Y,z]);

function ring(P,Q){
 if(P.length!==Q.length)return Infinity;
 let n=Infinity;
 for(const B of [Q,[...Q].reverse()])for(let k=0;k<P.length;k++){
  let c=0;
  for(let j=0;j<P.length;j++)c=Math.max(c,dist(P[j],B[(j+k)%P.length]));
  n=Math.min(n,c);
 }
 return n;
}

function attrs(P){
 const N=new Map(P.nodes.map(x=>[x.index,x])),atoms=new Map(),mods=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const k=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(k))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length===1)(k==='ATOM_ID_2001'?atoms:mods).set(n.values.owner,v[0]);
 }
 return [atoms,mods];
}

function loop(M,L){
 const P=[];
 for(const {edge,sense} of L.coedges){
  const e=M.edges.get(edge);
  if(e?.curve?.type!=='line'||!e.v||e.v.some(i=>!i))return null;
  P.push(M.vertices.get(e.v[sense?0:1]).p);
 }
 return P;
}

function round(M,L){
 if(L.coedges.length!==1)return null;
 const [{edge}]=L.coedges,e=M.edges.get(edge);
 let C=e?.curve;
 while(C?.type==='trimmed')C=C.basis;
 return C?.type==='circle'&&Math.abs(Math.abs(C.n[1])-1)<=A?[edge,C]:null;
}

function openOuter(pred){
 const E=[],sides=[],touching=pred.polygons.filter(q=>q[7].length);
 if(touching.length!==6||touching.some(q=>q[7].length!==1))throw Error('unexpected pocket boundary count');
 for(const [a,b] of around(pred.base)){
  const u=sub(b,a),len=Math.hypot(...u),D=u.map(v=>v/len);
  const position=t=>a.map((v,k)=>v+t*D[k]);
  const projected=q=>dot(sub(q,a),D);
  const on=q=>dist(position(projected(q)),q)<=T;
  const cuts=touching.map(q=>q[7][0]).filter(([q,r])=>on(q)&&on(r))
    .map(([q,r])=>[projected(q),projected(r)].sort((u,v)=>u-v)).sort((u,v)=>u[0]-v[0]);
  let last=0;
  for(const [x,y] of cuts){
   if(x<last-T||y>len+T||y-x<=T)throw Error('overlapping or zero footprint port');
   if(x>last+T)E.push([position(last),position(x)]);
   last=y;
  }
  if(last<len-T)E.push([position(last),b]);
  const F=[[...xyz([a],0)[0]],[...xyz([b],0)[0]],[...xyz([b],pred.baseTop)[0]]];
  for(const [x,y] of [...cuts].reverse()){
   for(const [t,h] of [[y,pred.baseTop],[y,pred.tip],[x,pred.tip],[x,pred.baseTop]])
    F.push(xyz([position(t)],h)[0]);
  }
  F.push(xyz([a],pred.baseTop)[0]);
  sides.push(F.filter((q,j)=>dist(q,F[(j+F.length-1)%F.length])>T));
 }
 for(const q of touching)E.push(...q[6]);
 const points=[], graph=new Map();
 function loc(a){
  const m=points.findIndex(v=>dist(a,v)<=T);
  if(m>=0)return m;
  points.push(a);return points.length-1;
 }
 for(const [a,b] of E){
  const x=loc(a),y=loc(b);
  if(x===y)throw Error('degenerate predicted boundary');
  if(!graph.has(x))graph.set(x,[]);
  if(!graph.has(y))graph.set(y,[]);
  graph.get(x).push(y);graph.get(y).push(x);
 }
 if([...graph.values()].some(v=>v.length!==2))throw Error('predicted outer trim is open or branches');
 const P=[points[0]];
 let old=0,now=graph.get(0)[0];
 while(now!==0&&P.length<=points.length){
  P.push(points[now]);
  [old,now]=[now,graph.get(now).find(i=>i!==old)];
 }
 if(now!==0||P.length!==points.length)throw Error('predicted upper cap is not one outer loop');
 return [xyz(P,pred.baseTop),sides];
}

function check(M,F,pred){
 if(F.length!==148)return null;
 const use=new Set(),matched={tops:[],walls:[],outerSides:[],cylinders:[],caps:[]};
 let max=0;
 function planar(P,choice=F){
  const candidates=[];
  for(const f of choice){
   if(use.has(f.id)||f.surface.type!=='plane'||f.loops.length!==1)continue;
   const W=loop(M,f.loops[0]);
   if(!W)continue;
   const r=ring(P,W);
   if(r<=T)candidates.push([f.id,r]);
  }
  if(candidates.length!==1)return null;
  const [[i,e]]=candidates;use.add(i);max=Math.max(max,e);
  return i;
 }
 for(const [j,i,G,Q,gap,d,R,B,possible] of pred.polygons){
  if(possible.length)throw Error('a predicted pocket crosses a cylinder');
  const topFace=planar(xyz(Q,pred.tip));
  if(topFace===null)return {failure:'stop top',j,i};
  matched.tops.push([j,topFace]);
  for(const [a,b] of R){
   const P=[xyz([a],pred.tip)[0],xyz([b],pred.tip)[0],xyz([b],pred.baseTop)[0],xyz([a],pred.baseTop)[0]];
   const k=planar(P);
   if(k===null)return {failure:'wall',j,i};
   matched.walls.push([j,k]);
  }
 }
 const [top,sides]=openOuter(pred);
 for(const [i,P] of sides.entries()){
  const v=planar(P);
  if(v===null)return {failure:'outer side',i,len:P.length};
  matched.outerSides.push(v);
 }
 const caps=[0,pred.baseTop].map(Y=>F.filter(f=>!use.has(f.id)&&f.surface.type==='plane'&&
     Math.abs(Math.abs(f.surface.n[1])-1)<=A&&Math.abs(f.surface.p[1]-Y)<=T));
 if(caps.some(c=>c.length!==1))return {failure:'cap candidates'};
 const capLoops=caps.map(([f],i)=>f.loops.map(l=>[l,loop(M,l)]));
 const Q=[xyz(pred.base,0),top];
 for(const [i,[f]] of caps.entries()){
  const res=capLoops[i].filter(([l,v])=>v&&ring(Q[i],v)<=T);
  if(res.length!==1)return {failure:'outer cap trim',i,expected:Q[i].length};
  max=Math.max(max,ring(Q[i],res[0][1]));
  use.add(f.id);
  matched.caps.push([f.id,Q[i].length]);
 }
 const internal=pred.polygons.filter(v=>!v[7].length);
 for(const [j,_,G,Q] of internal){
  const T0=xyz(Q,pred.baseTop);
  const m=capLoops[1].filter(([l,v])=>v&&ring(T0,v)<=T);
  if(m.length!==1)return {failure:'internal cap loop',j};
  max=Math.max(max,ring(T0,m[0][1]));
 }
 if(capLoops[0].length!==29||capLoops[1].length!==47)
  return {failure:'wrong cap loop populations',pop:capLoops.map(a=>a.length)};
 for(const [center,r] of pred.circles){
  const rs=caps.map(([f],i)=>f.loops.map(L=>round(M,L)).filter(v=>v&&
           dist(v[1].c,[center[0],i?pred.baseTop:0,center[1]])<=T&&Math.abs(v[1].r-r)<=T));
  if(rs.some(e=>e.length!==1))return {failure:'original circular cap rim'};
  const [[[a,A0]],[[b,B0]]]=rs;
  const m=F.filter(f=>!use.has(f.id)&&f.surface.type==='cylinder'&&
    f.loops.some(L=>L.coedges.some(o=>o.edge===a))&&f.loops.some(L=>L.coedges.some(o=>o.edge===b)));
  if(m.length!==1)return {failure:'original cylinder incidence'};
  const [f]=m,S=f.surface;
  const e=Math.max(dist([S.p[0],S.p[2]],center),Math.abs(S.r-r),
      dist(A0.c,[center[0],0,center[1]]),dist(B0.c,[center[0],pred.baseTop,center[1]]));
  if(e>T||Math.abs(Math.abs(S.a[1])-1)>A)return {failure:'original cylinder support'};
  use.add(f.id);max=Math.max(max,e);
  matched.cylinders.push([f.id,a,b]);
 }
 if(use.size!==F.length)return {failure:'unmatched final faces',matched:use.size,expected:F.length};
 return {matched,max,portCount:pred.polygons.length-internal.length,capLoops:capLoops.map(v=>v.length)};
}

let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(raw).digest('hex');
  if(found||h!==K.file)continue;
  found=true;
  const all=streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
  const R=sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(R.error)throw Error('bad framing');
  const result=[];
  for(const [i,u] of R.out.entries()){
   const latter=R.out[i+1];
   if(u.kind!=='partition'||latter?.kind!=='deltas')continue;
   const bytes=Buffer.from(u.body),parsed=XT.parse(bytes,true);
   if(parsed.error)throw Error('bad partition');
   const q=delta(Buffer.from(latter.body),{bytes,parsed},XT,(g,live)=>{
    if(g.id!==7147)return;
    const P={...parsed,nodes:[...live.values()]};
    if(topology(P).errors.length)throw Error('bad native topology');
    const [atoms,mods]=attrs(P),M=build(P),F=M.faces.filter(f=>atoms.get(f.body)===122&&mods.get(f.body)===57);
    const hit=check(M,F,K);
    if(!hit||hit.failure)throw Error('stop prediction: '+JSON.stringify(hit));
    const ctrl=[{...K,tip:K.tip+1e-6},{...K,tip:2*K.baseTop-K.tip}].map(P=>check(M,F,P));
    if(ctrl.some(q=>q&&!q.failure))throw Error('alternate depth also matches');
    result.push({state:g.id,feature:57,body:122,totalFaces:F.length,controlsRejected:ctrl.length,maxMetres:hit.max,portCount:hit.portCount,capLoops:hit.capLoops,matched:hit.matched});
   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native history replay stopped: '+JSON.stringify({error:q.error,mismatch:q.mismatch}));
  }
  if(result.length!==1)throw Error('missing unique cut body state');
  console.log(JSON.stringify(result[0]));
 }
}
if(!found)throw Error('missing original file');
