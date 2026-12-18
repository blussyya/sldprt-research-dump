'use strict';

// EXP-841. Rebuild each rectangular boss from the archived sketch and depth.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const Q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_rectangle_copies.py'),root,maps,'-']));
const K={[Q.file.slice(0,8)]:[Q.stream,Q.feature]};
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const scale=(a,t)=>a.map(v=>v*t);
const dist=(a,b)=>Math.hypot(...sub(a,b));
const around=(a,b,t)=>Math.abs(a-b)<=t;
const axis=(a,b)=>around(Math.abs(dot(a,b)),1,A);
const edgeIds=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
const planeDistance=(S,Q)=>Math.abs(dot(sub(Q,S.p),S.n));
const samePlane=(S,Q)=>axis(S.n,Q.n)&&planeDistance(S,Q.p)<=T;
const curve=e=>{let C=e.curve;while(C?.type==='trimmed')C=C.basis;return C;};
const surface=f=>JSON.stringify(f.surface);

function attrs(V){
 const N=new Map(V.nodes.map(q=>[q.index,q])),a=new Map(),f=new Map();
 for(const q of V.nodes){
  if(q.type!==81)continue;
  const key=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  if(key!=='ATOM_ID_2001'&&key!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const value=q.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(value.length===1)(key==='ATOM_ID_2001'?a:f).set(q.values.owner,value[0]);
 }
 return [a,f];
}

function snapshot(V,g){
 if(topology(V).errors.length)throw Error('native topology at '+g.id);
 const M=build(V),[a,f]=attrs(V);
 return {M,a,f,to:g.to,nodes:V.nodes};
}

function scoped(s,feature,id){
 const ids=[...s.a].filter(([k,v])=>v===id&&s.f.get(k)===feature);
 if(ids.length!==1)throw Error('wrong native owner '+feature);
 const [b]=ids[0],faces=s.M.faces.filter(v=>v.body===b);
 const edges=new Map();
 for(const f of faces)for(const j of edgeIds(f)){
  if(!edges.has(j))edges.set(j,[]);
  edges.get(j).push(f);
 }
 return {...s,faces,edges,body:b};
}

function construct(Q,c={}) {
 const G=Q.geometry,U=G.seed;
 const minU=Math.min(...U.map(v=>v[0])),maxU=Math.max(...U.map(v=>v[0]));
 const minV=Math.min(...U.map(v=>v[1])),maxV=Math.max(...U.map(v=>v[1]));
 const seed=[[minU,minV],[maxU,minV],[maxU,maxV],[minU,maxV]];
 const mirror=G.mirrorAxis+(c.shiftAxis??0);
 const dir=scale(G.direction,1+(c.shiftPitch??0)/Q.distance);
 const extra=c.negative?-Q.depth:Q.depth;
 const world=(u,v,w)=>[0,3,6].map(k=>dot(G.rotation.slice(k,k+3),sub([u,v,w],G.inverseOrigin)));
 const result=[];
 for(const m of [false,true])for(const y of [false,true]){
  const P=seed.map(([a,b])=>[(m?2*mirror-a:a)+(y?dir[0]:0),b+(y?dir[1]:0)]);
  const low=P.map(([a,b])=>world(a,b,0)),high=P.map(([a,b])=>world(a,b,extra));
  const row=Number(m)*2+Number(y);
  result.push({row,side:'end',vertices:high});
  for(let k=0;k<4;k++){
   const j=(k+1)%4;
   result.push({row,side:k,vertices:[low[k],low[j],high[j],high[k]]});
  }
 }
 return result;
}

function compare(expected,native){
 const out=[];
 for(const w of expected){
  const hit=[];
  for(const f of native.faces){
   if(f.surface.type!=='plane'||f.loops.length!==1||f.loops[0].coedges.length!==4)continue;
   const edges=f.loops[0].coedges.map(q=>native.M.edges.get(q.edge));
   if(edges.some(e=>curve(e)?.type!=='line'||e.v?.length!==2||e.v.some(v=>!v)))continue;
   const ids=[...new Set(edges.flatMap(e=>e.v))];
   if(ids.length!==4)continue;
   const V=ids.map(k=>native.M.vertices.get(k).p);
   const matched=w.vertices.map(q=>V.map((v,j)=>[j,dist(q,v)]).filter(v=>v[1]<=T));
   if(matched.some(q=>q.length!==1)||new Set(matched.map(q=>q[0][0])).size!==4)continue;
   const map=matched.map(q=>q[0][0]);
   const P=map.map((k,j)=>[ids[k],ids[map[(j+1)%4]]]);
   if(!P.every(([a,b])=>edges.some(q=>q.v.includes(a)&&q.v.includes(b))))continue;
   const residual=Math.max(...matched.map(q=>q[0][1]),...w.vertices.map(x=>planeDistance(f.surface,x)));
   if(residual>T)continue;
   const f64=w.vertices.map((q,i)=>q.every((x,j)=>Object.is(x,V[map[i]][j])));
   const f32=w.vertices.map((q,i)=>q.every((x,j)=>Object.is(Math.fround(x),Math.fround(V[map[i]][j]))));
   hit.push({row:w.row,side:w.side,id:f.id,maxMetres:residual,f64,f32,nativeVertices:map.map(j=>ids[j])});
  }
  if(hit.length>1)throw Error('ambiguous complete trim loop');
  if(hit.length===1)out.push(hit[0]);
 }
 return out;
}
const rows=[],seen=new Set();
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(bytes).digest('hex'),k=h.slice(0,8);
  if(!K[k]||seen.has(k))continue;
  seen.add(k);
  const [stream,feature]=K[k],n=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[stream].name;
  const S=P.streams(bytes);

  const part=P.sections(S[n.replace(/-ResolvedFeatures$/,'-Partition')],0),keep=[],priors=new Map(),out=[];
  function now(V,g) {
   const [at,f]=attrs(V);
   const body=[...f].filter(([,j])=>j===feature);
   const incoming=priors.get(g.id);
   if(!body.length&&!incoming)return;
   const X=snapshot(V,g);
   for(const [b] of body){
    const s=scoped(X,feature,at.get(b));
    keep.push({scope:s,id:g.id,body:b,atom:at.get(b),to:g.to,feature});
    if(g.to)priors.set(g.to,X);
   }
   if(incoming)priors.set(g.id,X);
  }
  for(const [j,sec] of part.out.entries()){
   if(sec.kind!=='partition')continue;
   const b=Buffer.from(sec.body),parsed=XT.parse(b,true);
   if(parsed.error)throw Error(parsed.error);
   const next=part.out[j+1],id='final:'+j;
   now(parsed,{id,to:null});
   if(next?.kind!=='deltas')continue;
   const res=delta(Buffer.from(next.body),{bytes:b,parsed},XT,(g,live)=>{
    const V={...parsed,nodes:[...live.values()]};
    if(g.prev===0&&g.header[4]===0&&keep.some(t=>t.id===id)){
      for(const t of keep.filter(t=>t.id===id))t.to=g.id;
      priors.set(g.id,1);
    }
    now(V,g);
   });
   if(res.error||Object.keys(res.mismatch??{}).length)throw Error(JSON.stringify(res.error??res.mismatch));
  }
  for(const a of keep){
   const X=priors.get(a.to),A=a.scope;
   if(!X||!X.a.has(a.body)){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingPrevious:true});continue;}
   const owner=X.f.get(a.body);
   if(!owner){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingOwner:true});continue;}
   const B=scoped(X,owner,X.a.get(a.body));
   const old=new Set(B.faces.map(surface)),newFaces=A.faces.filter(v=>!old.has(surface(v)));
   const names=Object.fromEntries([...new Set(newFaces.map(v=>v.surface.type))].map(t=>[t,newFaces.filter(v=>v.surface.type===t).length]));
   const shapes=construct(Q);
   const actual=compare(shapes,A);
   const prior=compare(shapes,B);
   const negative=compare(construct(Q,{negative:true}),A);
   const wrongAxis=compare(construct(Q,{shiftAxis:1e-6}),A);
   const wrongPitch=compare(construct(Q,{shiftPitch:1e-6}),A);
   const newIDs=new Set(newFaces.map(f=>f.id));
   if(a.id!==1503||a.to!==1512||a.atom!==106||X.a.get(a.body)!==105||owner!==117||
      actual.length!==20||newFaces.length!==20||actual.some(w=>!newIDs.has(w.id))||
      new Set(actual.map(x=>x.id)).size!==20||prior.length||negative.length||
      wrongAxis.length!==10||wrongPitch.length!==10)
    throw Error(JSON.stringify({id:a.id,pre:a.to,
      actual:actual.length,prior:prior.length,negative:negative.length,wrongAxis:wrongAxis.length,wrongPitch:wrongPitch.length}));
   const byVertex=new Map();
   for(const q of actual)q.nativeVertices.forEach((id,j)=>{
    const old=byVertex.get(id)??[true,true];
    byVertex.set(id,[old[0]&&q.f64[j],old[1]&&q.f32[j]]);
   });
   if(byVertex.size!==32)throw Error('wrong unique native vertex count');
   out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,priorAtom:X.a.get(a.body),priorFeature:owner,
             faces:A.faces.length,before:B.faces.length,matched:actual,
             controls:{prior:prior.length,negative:negative.length,wrongAxis:wrongAxis.length,wrongPitch:wrongPitch.length},
             maxMetres:Math.max(...actual.map(w=>w.maxMetres)),
             uniqueVertices:byVertex.size,uniqueF64:[...byVertex.values()].filter(x=>x[0]).length,
             uniqueF32:[...byVertex.values()].filter(x=>x[1]).length});
  }
  if(out.length!==1)throw Error('wrong owning state count');
  rows.push({file:k,feature,stream,depth:Q.depth,states:out});
 }
}
function normAxis(v,a){return Math.hypot(v[1]*a[2]-v[2]*a[1],v[2]*a[0]-v[0]*a[2],v[0]*a[1]-v[1]*a[0]);}
if(seen.size!==1)throw Error('missing fixture');
console.log(JSON.stringify(rows));
