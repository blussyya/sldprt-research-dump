'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [root,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const {sections,streams}=require(reader+'/src/parasolid/partition');
const XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {topology}=require(reader+'/src/parasolid/topology'),{build}=require(reader+'/src/brep/native');
const {delta}=require('../EXP659/delta_with_forks.cjs');

const file='49282cec8e82a23a192753383a33305a38394c2ba287308b704bff145d510687';
const targets=[9123,9667],result=[],native=[];
const issues=['NURBS 1823: control size','NURBS 1823: knot sizes'];

function view(X,id){
 const N=new Map(X.nodes.map(q=>[q.index,q])),n=N.get(1823),v=n.values;
 assert.equal(n.type,136);
 assert.equal(v.periodic&&v.closed&&!v.rational,true);
 assert.equal(v.degree,3);
 assert.equal(v.vertex_dim,3);
 assert.equal(v.n_vertices,67);
 assert.equal(v.n_knots,67);
 const vc=N.get(v.bspline_vertices),mk=N.get(v.knot_mult),kn=N.get(v.knots);
 assert.deepEqual([vc.length,mk.length,kn.length],[219,73,73]);
 const storage=vc.values.vertices,mu=mk.values.mult,k=kn.values.knots;
 const num=v.vertex_dim*v.n_vertices,end=v.n_knots;
 const active=storage.slice(0,num),counts=mu.slice(0,end),unique=k.slice(0,end);
 assert(storage.slice(num).every(x=>x===0));
 const kTail=k.slice(end),mTail=mu.slice(end);
 assert.deepEqual(kTail,[k[67],k[68],k[67],k[68],null,null]);
 assert(kTail[0]>unique.at(-1)&&kTail[1]>kTail[0]);
 assert.deepEqual(mTail,[1,1,1,1,0,0]);
 assert(unique.every((x,i)=>!i||x>unique[i-1]));
 const T=unique.flatMap((x,i)=>Array.from({length:counts[i]},()=>x));
 const raw=mu.reduce((a,b)=>a+b,0);
 assert.equal(T.length,v.n_vertices+v.degree+1);
 assert.equal(raw,T.length+4);
 const ctrl=Array.from({length:v.n_vertices},(_,i)=>active.slice(3*i,3*i+3));
 assert.deepEqual(ctrl[0],ctrl.at(-1));
 const base={type:'bspline',degree:v.degree,ctrl,knots:T,closed:true,periodic:true,weights:null};
 const range=G.curveRange(base);
 assert.deepEqual(range,[0,1]);
 const closure=G.dist(G.curvePoint(base,range[0]),G.curvePoint(base,range[1]));
 assert.equal(closure,0);
 assert.deepEqual(topology(X).errors,issues);
 // Change only the in-memory views. The declared counts and raw nodes stay intact.
 const views=new Map([[vc.index,['vertices',active]],[mk.index,['mult',counts]],[kn.index,['knots',unique]]]);
 const Y={...X,nodes:X.nodes.map(q=>{
  if(!views.has(q.index))return q;
  const [k,a]=views.get(q.index);
  return {...q,length:a.length,values:{...q.values,[k]:a}};
 })};
 assert.deepEqual(topology(Y).errors,[]);
 let wrong=0;
 for(const remove of [1,2])if(T.length-counts.at(-remove)!==v.n_vertices+v.degree+1)wrong++;
 assert.equal(wrong,2);
 result.push({state:id,storedSizes:[vc.length,mk.length,kn.length],countedSizes:[num,end,end],
              knotsExpanded:T.length,allPositiveKnotMultiplicities:raw,range,closure,
              tailMultiplicities:mTail,tailKnotDuplicatePairs:2,suffixControlZeroScalars:storage.length-num,
              rawIssues:issues,viewIssues:topology(Y).errors,droppedActiveKnotControlsWrong:wrong});
 return {Y,nurbs:N.get(1819).values.node_id,base};
}

function trims(Y,id,base){
 const M=build(Y),get=s=>s.type==='swept'&&s.curve.node===id;
 for(const f of M.faces.filter(f=>get(f.surface))){
  const s=f.surface,d=G.unit(s.d),flat=q=>G.sub(q,G.mul(d,G.dot(q,d)));
  const u=G.unit(G.cross(d,Math.abs(d[0])<.9?[1,0,0]:[0,1,0]));
  const a={...base,ctrl:base.ctrl.map(flat)},b={...a,ctrl:a.ctrl.map(k=>G.add(k,G.mul(u,1e-6)))};
  const V=[...new Set(f.loops.flatMap(l=>l.coedges.flatMap(q=>M.edges.get(q.edge).v??[])))];
  assert.equal(V.length,4);
  const vertices=V.map(k=>{
   const P=flat(M.vertices.get(k).p);
   return [k,G.curveProject(a,P).d,G.curveProject(b,P).d];
  });
  assert(vertices.every(([,good])=>good<=2e-8));
  native.push({face:f.id,vertices});
 }
}

const seen=new Set();
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),h=createHash('sha256').update(raw).digest('hex');
 if(h!==file||seen.has(h))continue;
 seen.add(h);
 const S=sections(streams(raw)['Contents/Config-0-Partition'],0).out;
 const s=S[0];assert(s.kind==='partition'&&S[1].kind==='deltas');
 const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
 assert(!parsed.error);
 const f=view(parsed,'final');
 trims(f.Y,f.nurbs,f.base);
 const d=delta(Buffer.from(S[1].body),{bytes,parsed},XT,(g,live)=>{
  if(targets.includes(g.id))view({...parsed,nodes:[...live.values()]},g.id);
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length,d.error);
}
assert.equal(seen.size,1);
assert.equal(result.length,3);
assert.equal(native.length,8);
const w=native.flatMap(q=>q.vertices);
assert.equal(w.filter(v=>v[2]>2e-8).length,28);
console.log(JSON.stringify({file,node:1823,views:result,bar:2e-8,shift:1e-6,native},null,2));
